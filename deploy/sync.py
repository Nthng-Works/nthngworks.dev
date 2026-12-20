"""Fetch GitHub main first, validate it, deploy it, or restore the previous files."""
import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import time
import urllib.request
import urllib.error
from integrity import build_manifest, live_matches, version_site_assets

BASE = Path('/opt/nthngworks-deploy')
REPO = BASE / 'repo'
SITE = Path('/opt/nthngworks/site')
MONITOR = Path('/opt/nthng-monitor')
ORIGIN = 'https://github.com/Nthng-Works/nthngworks.dev.git'
FILES = ['collector.py', 'server.py', 'index.html', 'compose.yaml', 'nthng-monitor.service']

def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)

def git(*args):
    return run('git', '-C', str(REPO), *args, capture_output=True, text=True, env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'}).stdout.strip()

def mirror(source, destination):
    if destination.resolve() != SITE or destination.is_symlink():
        raise RuntimeError('Unexpected deployment directory')
    run('rsync', '-a', '--delete', str(source) + '/', str(destination) + '/')

def web_status(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'NthngMonitor/1.0'})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()

def check_live(commit):
    status, body = web_status('https://nthngworks.dev/version.json?deploy=' + commit)
    if status != 200 or json.loads(body)['commit'] != commit:
        raise RuntimeError('Public version does not match the GitHub commit')
    for path in ('/', '/app.js', '/styles.css', '/privacy.html', '/terms.html', '/cookies.html'):
        status, content = web_status('https://nthngworks.dev' + path + '?deploy=' + commit)
        if status != 200:
            raise RuntimeError('Public resource failed: ' + path)
        if path == '/' and (b'data-theme="dark"' not in content or not re.search(rb'src="/app\.js(?:\?[^\"]*)?"', content)):
            raise RuntimeError('Public homepage does not contain the deployed dark layout')
    for path in ('/', '/api/metrics', '/api/logs?container=anything'):
        if web_status('https://status.nthngworks.dev' + path)[0] != 401:
            raise RuntimeError('Dashboard authentication check failed: ' + path)

def apply_monitor(source, collector_changed, web_changed):
    for name in FILES:
        target = MONITOR / name
        if not target.exists() or target.read_bytes() != (source / name).read_bytes():
            shutil.copyfile(source / name, target)
            target.chmod(0o644)
    shutil.copyfile(MONITOR / 'nthng-monitor.service', '/etc/systemd/system/nthng-monitor.service')
    run('systemctl', 'daemon-reload')
    if collector_changed:
        run('systemctl', 'restart', 'nthng-monitor')
    if web_changed:
        run('docker', 'compose', '-f', str(MONITOR / 'compose.yaml'), 'up', '-d', '--force-recreate', '--wait', '--wait-timeout', '90', cwd=MONITOR)

def main():
    BASE.mkdir(parents=True, exist_ok=True)
    with (BASE / 'deploy.lock').open('w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        if not REPO.exists():
            run('git', 'clone', '--no-checkout', ORIGIN, str(REPO))
        if git('remote', 'get-url', 'origin') != ORIGIN:
            raise RuntimeError('Repository origin differs from the authorized GitHub repo')
        git('fetch', '--quiet', '--no-tags', 'origin', 'main')
        commit = git('rev-parse', 'FETCH_HEAD')
        if not re.fullmatch('[a-f0-9]{40}', commit):
            raise RuntimeError('Unexpected commit identifier')
        deployed_file, failed_file = BASE / 'deployed-commit', BASE / 'failed-commit'
        deployed = deployed_file.read_text().strip() if deployed_file.exists() else ''
        if failed_file.exists() and commit == failed_file.read_text().strip():
            return
        manifest_file = BASE / 'deployed-files.json'
        if commit == deployed:
            if live_matches(manifest_file, commit, SITE, MONITOR):
                return
            print('Live files differ from GitHub; restoring the verified commit.', flush=True)
        if deployed:
            git('merge-base', '--is-ancestor', deployed, commit)
        with tempfile.TemporaryDirectory(prefix='release-', dir=BASE) as folder:
            release = Path(folder)
            archive = release / 'source.tar'
            with archive.open('wb') as stream:
                run('git', '-C', str(REPO), 'archive', '--format=tar', commit, stdout=stream)
            with tarfile.open(archive) as source:
                if any(member.issym() or member.islnk() for member in source.getmembers()):
                    raise RuntimeError('Deployment source cannot contain symlinks')
                source.extractall(release, filter='data')
            run('python3', str(release / 'tests/check.py'), cwd=release)
            version_site_assets(release / 'site', commit)
            backup = BASE / 'backups' / (datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + commit[:7])
            backup.mkdir(parents=True)
            shutil.copytree(SITE, backup / 'site')
            (backup / 'monitor').mkdir()
            for name in FILES:
                shutil.copyfile(MONITOR / name, backup / 'monitor' / name)
            changed = {name for name in FILES if (MONITOR / name).read_bytes() != (release / 'monitor' / name).read_bytes()}
            try:
                mirror(release / 'site', SITE)
                (SITE / 'version.json').write_text(json.dumps({'commit': commit, 'deployed_at': datetime.datetime.now(datetime.timezone.utc).isoformat()}))
                apply_monitor(release / 'monitor', bool(changed & {'collector.py', 'nthng-monitor.service'}), bool(changed & {'server.py', 'index.html', 'compose.yaml'}))
                last_error = None
                for attempt in range(3):
                    try:
                        check_live(commit)
                        last_error = None
                        break
                    except Exception as error:
                        last_error = error
                        if attempt < 2:
                            time.sleep(3)
                if last_error:
                    raise last_error
            except Exception:
                mirror(backup / 'site', SITE)
                apply_monitor(backup / 'monitor', bool(changed & {'collector.py', 'nthng-monitor.service'}), bool(changed & {'server.py', 'index.html', 'compose.yaml'}))
                failed_file.write_text(commit + '\n')
                raise
            deployed_file.write_text(commit + '\n')
            manifest_temp = manifest_file.with_suffix('.tmp')
            manifest_temp.write_text(json.dumps(build_manifest(release, commit, FILES)))
            manifest_temp.replace(manifest_file)
            if failed_file.exists():
                failed_file.unlink()
            print('Deployed verified GitHub main commit ' + commit, flush=True)

if __name__ == '__main__':
    main()
