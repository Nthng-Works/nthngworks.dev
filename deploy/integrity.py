"""Compare deployed source bytes with a manifest built from GitHub source."""
import hashlib
import json
from pathlib import Path

def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def build_manifest(source, commit, monitor_files):
    files = {'site/' + path.relative_to(source / 'site').as_posix(): fingerprint(path)
             for path in (source / 'site').rglob('*') if path.is_file()}
    files.update({'monitor/' + name: fingerprint(source / 'monitor' / name) for name in monitor_files})
    return {'commit': commit, 'files': files}

def live_matches(manifest_path, commit, site, monitor):
    try:
        manifest = json.loads(manifest_path.read_text())
        if manifest['commit'] != commit or not manifest['files']:
            return False
        expected_site = {name[5:] for name in manifest['files'] if name.startswith('site/')}
        actual_site = {path.relative_to(site).as_posix() for path in site.rglob('*')
                       if path.is_file() and path.relative_to(site).as_posix() != 'version.json'}
        if expected_site != actual_site:
            return False
        for name, digest in manifest['files'].items():
            parts = Path(name).parts
            if '..' in parts or len(parts) < 2 or parts[0] not in ('site', 'monitor'):
                return False
            root = site if parts[0] == 'site' else monitor
            path = root.joinpath(*parts[1:])
            if path.is_symlink() or not path.is_file() or fingerprint(path) != digest:
                return False
        return json.loads((site / 'version.json').read_text())['commit'] == commit
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False
