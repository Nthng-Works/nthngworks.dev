"""Dependency-free checks run before publishing and again on the VPS."""
import ast
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import re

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

for folder in ('site','monitor','deploy'):
    for path in (ROOT / folder).rglob('*'):
        if path.is_file():
            assert path.name != 'credentials.json' and not path.name.endswith(('.pem','.key','.sqlite')), path
            if path.suffix in ('.html','.css','.js','.py','.ps1','.md','.yaml','.service','.timer'):
                text = path.read_text(encoding='utf-8')
                assert not re.search(r'(?:github_pat_|ghp_)[A-Za-z0-9_]{20,}|-----BEGIN (?:OPENSSH|RSA|EC) PRIVATE KEY', text), path
print('PASS: Python syntax, local resources, section links, browser bindings, dark default, no dynamic code execution, metric calculations, redaction, and source credential checks.')
