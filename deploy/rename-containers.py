"""Persist explicit Compose names and rename existing containers without restarting."""
import json
from pathlib import Path
import re
import subprocess

def run(*args, capture=False, cwd=None):
    result = subprocess.run(args, check=True, capture_output=capture, text=True, cwd=cwd)
    return result.stdout.strip() if capture else None

def update_compose(text, services):
    lines = text.splitlines(keepends=True)
    newline = '\r\n' if '\r\n' in text else '\n'
    output, found, active, selected = [], set(), False, None
    for line in lines:
        if line.strip() == 'services:' and not line.startswith(' '):
            active = True
        elif line.strip() and not line.startswith((' ', '#')):
            active, selected = False, None
        match = re.fullmatch(r'  ([a-zA-Z0-9_-]+):\s*', line)
        if active and match:
            selected = match[1] if match[1] in services else None
            output.append(line)
            if selected:
                found.add(selected)
                output.append('    container_name: ' + services[selected][1] + newline)
            continue
        if selected and re.match(r'^    container_name\s*:', line):
            continue
        output.append(line)
    if found != set(services):
        raise RuntimeError('Expected Compose services were not all found: ' + str(set(services) - found))
    return ''.join(output)

def main():
    import fcntl
    configuration = json.loads((Path(__file__).parent / 'container-names.json').read_text())
    with Path('/opt/nthngworks-deploy/deploy.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        selected = []
        for project in configuration:
            for service, (old, new) in project['services'].items():
                ids = run('docker', 'ps', '-aq', '--filter', 'label=com.docker.compose.project=' + project['project'], '--filter', 'label=com.docker.compose.service=' + service, capture=True).splitlines()
                if len(ids) != 1:
                    raise RuntimeError('Expected exactly one container for ' + project['project'] + '/' + service)
                container = json.loads(run('docker', 'inspect', ids[0], capture=True))[0]
                if container['Name'].lstrip('/') not in (old, new):
                    raise RuntimeError('Unexpected current name for ' + service)
                existing = subprocess.run(['docker', 'inspect', new], capture_output=True, text=True)
                if existing.returncode == 0 and json.loads(existing.stdout)[0]['Id'] != container['Id']:
                    raise RuntimeError('Requested name is already in use: ' + new)
                selected.append((container, new))
        originals = {}
        try:
            for project in configuration:
                path = Path(project['compose'])
                if path.is_symlink() or path.resolve() != path:
                    raise RuntimeError('Unexpected Compose path')
                originals[path] = path.read_bytes()
                changed = update_compose(originals[path].decode('utf-8'), project['services'])
                path.write_bytes(changed.encode('utf-8'))
                run('docker', 'compose', '-f', str(path), 'config', '--quiet', cwd=path.parent)
        except Exception:
            for path, content in originals.items():
                path.write_bytes(content)
            raise
        renamed = []
        try:
            for container, new in selected:
                old = container['Name'].lstrip('/')
                if old != new:
                    run('docker', 'rename', container['Id'], new)
                    renamed.append((container['Id'], old))
                after = json.loads(run('docker', 'inspect', new, capture=True))[0]
                if after['State']['StartedAt'] != container['State']['StartedAt']:
                    raise RuntimeError('Container restarted unexpectedly: ' + new)
                print(old + ' -> ' + new, flush=True)
        except Exception:
            for container_id, old in reversed(renamed):
                run('docker', 'rename', container_id, old)
            for path, content in originals.items():
                path.write_bytes(content)
            raise
        bootstrap = Path('/opt/nthng-monitor/deploy.py')
        if bootstrap.exists():
            original = bootstrap.read_text()
            bootstrap.write_text(original.replace('fps-portal-caddy-1', 'nthng-proxy'))
        # Cached logs refer to the same container IDs, so carry them to the new
        # names immediately instead of waiting for the next one-minute refresh.
        logs_path = Path('/var/lib/nthng-monitor/public/logs.json')
        if logs_path.exists():
            logs = json.loads(logs_path.read_text())
            for project in configuration:
                for old, new in project['services'].values():
                    if old in logs:
                        previous = logs.pop(old)
                        logs.setdefault(new, previous)
            temporary = logs_path.with_suffix('.rename.tmp')
            temporary.write_text(json.dumps(logs, separators=(',', ':')))
            temporary.chmod(0o644)
            temporary.replace(logs_path)
        print('All Compose configurations validated; container identities and start times preserved.')

if __name__ == '__main__':
    main()
