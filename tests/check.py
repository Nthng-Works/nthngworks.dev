"""Dependency-free checks run before publishing and again on the VPS."""
import ast
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.references, self.anchors = set(), [], []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            assert attrs['id'] not in self.ids, 'Duplicate ID: ' + attrs['id']
            self.ids.add(attrs['id'])
        for field in ('src', 'href'):
            value = attrs.get(field, '')
            if value.startswith('/') and not value.startswith('//'):
                self.references.append(value)
            if value.startswith('#') and len(value) > 1:
                self.anchors.append(value[1:])

for path in ROOT.rglob('*.py'):
    if '.git' not in path.parts:
        ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
for path in (ROOT / 'site').glob('*.html'):
    page = Page()
    text = path.read_text(encoding='utf-8')
    page.feed(text)
    for reference in page.references:
        resource = reference.lstrip('/').split('?')[0] or 'index.html'
        assert (ROOT / 'site' / resource).is_file(), (path, reference)
    for anchor in page.anchors:
        assert anchor in page.ids, (path, anchor)
    assert 'support@nthngworks.dev' in text or path.name == 'index.html'

home = (ROOT / 'site/index.html').read_text(encoding='utf-8')
assert 'data-theme="dark"' in home
page = Page(); page.feed(home)
app = (ROOT / 'site/app.js').read_text(encoding='utf-8')
for identifier in re.findall(r"\$\('([^']+)'\)", app):
    assert identifier in page.ids, identifier
assert not re.search(r'\beval\s*\(|new\s+Function\s*\(', app)
assert 'https://skript.nthngworks.dev/' in home
assert 'https://github.com/Nthng-Works/nthngworks.dev' in home
commissions = json.loads((ROOT / 'site/commissions.json').read_text(encoding='utf-8'))
assert isinstance(commissions, list)
for entry in commissions:
    for field in ('title', 'client', 'summary'):
        assert isinstance(entry.get(field), str) and entry[field].strip(), field
    assert re.fullmatch(r'20\d{2}', str(entry.get('year', ''))), 'Commission year'
    assert isinstance(entry.get('tags', []), list) and all(isinstance(tag, str) for tag in entry.get('tags', []))
    if entry.get('url'):
        url = urlsplit(entry['url'])
        assert url.scheme == 'https' and url.netloc and not url.username and not url.password
    if entry.get('image'):
        image = entry['image']
        assert image.startswith('/') and not image.startswith('//') and '..' not in Path(image).parts
        assert (ROOT / 'site' / image.lstrip('/')).is_file(), image

spec = importlib.util.spec_from_file_location('collector', ROOT / 'monitor/collector.py')
collector = importlib.util.module_from_spec(spec); spec.loader.exec_module(collector)
raw = {'cpu_total':1200,'cpu_idle':700,'mem_total':1000,'mem_used':400,'swap_total':0,'swap_used':0,'disk_total':1000,'disk_used':200,'network':[12000,6000],'uptime':10,'load':[0,0,0],'cores':4,'hostname':'fixture'}
previous = dict(raw,cpu_total=1000,cpu_idle=600,network=[10000,5000])
sample = collector.host_metrics(raw,previous,10)
assert sample['cpu'] == 50 and sample['memory'] == 40 and sample['disk'] == 20
assert sample['rx'] == 200 and sample['tx'] == 100
assert collector.host_metrics(raw,None,10)['cpu'] is None
for text in ('token=example-secret','Authorization: Bearer example-secret','Authorization: Basic example-secret','Bearer example-secret'):
    assert 'example-secret' not in collector.redact(text)

spec = importlib.util.spec_from_file_location('integrity', ROOT / 'deploy/integrity.py')
integrity = importlib.util.module_from_spec(spec); spec.loader.exec_module(integrity)
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    site, monitor = root / 'site', root / 'monitor'
    site.mkdir(); monitor.mkdir()
    (site / 'index.html').write_text('dark homepage')
    (monitor / 'collector.py').write_text('original collector')
    commit = 'a' * 40
    (site / 'version.json').write_text(json.dumps({'commit': commit}))
    # Runtime version metadata is deliberately not part of the source manifest.
    manifest = integrity.build_manifest(root, commit, ['collector.py'])
    manifest['files'].pop('site/version.json')
    manifest_path = root / 'manifest.json'
    manifest_path.write_text(json.dumps(manifest))
    assert integrity.live_matches(manifest_path, commit, site, monitor)
    (site / 'index.html').write_text('old corporate homepage')
    assert not integrity.live_matches(manifest_path, commit, site, monitor)

    (site / 'index.html').write_text('dark homepage')
    (site / 'unexpected.html').write_text('stale extra file')
    assert not integrity.live_matches(manifest_path, commit, site, monitor)
    (site / 'unexpected.html').unlink()
    (monitor / 'collector.py').write_text('changed collector')
    assert not integrity.live_matches(manifest_path, commit, site, monitor)
    (monitor / 'collector.py').write_text('original collector')
    (site / 'version.json').write_text(json.dumps({'commit': 'b' * 40}))
    assert not integrity.live_matches(manifest_path, commit, site, monitor)

with tempfile.TemporaryDirectory() as folder:
    site = Path(folder)
    page = site / 'index.html'
    page.write_text('<link href="/styles.css"><script src="/app.js?v=old"></script><script src="https://example.com/remote.js"></script><a href="#projects">Projects</a>')
    integrity.version_site_assets(site, 'a' * 40)
    generated = page.read_text()
    assert '/styles.css?v=' + 'a' * 40 in generated
    assert '/app.js?v=' + 'a' * 40 in generated and '?v=old' not in generated
    assert 'https://example.com/remote.js' in generated and 'href="#projects"' in generated
    integrity.version_site_assets(site, 'b' * 40)
    assert '?v=' + 'a' * 40 not in page.read_text()

for folder in ('site','monitor','deploy'):
    for path in (ROOT / folder).rglob('*'):
        if path.is_file():
            assert path.name != 'credentials.json' and not path.name.endswith(('.pem','.key','.sqlite')), path
            if path.suffix in ('.html','.css','.js','.py','.ps1','.md','.yaml','.service','.timer'):
                text = path.read_text(encoding='utf-8')
                assert not re.search(r'(?:github_pat_|ghp_)[A-Za-z0-9_]{20,}|-----BEGIN (?:OPENSSH|RSA|EC) PRIVATE KEY', text), path
print('PASS: source checks, browser bindings, dark default, metric calculations, redaction, credentials, and deployment drift detection (homepage, extra files, monitor, version).')
