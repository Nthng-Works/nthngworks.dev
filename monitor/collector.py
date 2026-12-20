"""Read-only host collector. Runs on the host; never accepts web input."""
import collections
import concurrent.futures
import json
import os
from pathlib import Path
import re
import shutil
import socket
import sqlite3
import subprocess
import time
import urllib.request

DATA = Path(os.environ.get('MONITOR_DATA', '/var/lib/nthng-monitor'))
LOGS = Path('/var/lib/docker/volumes/fps-portal_caddy_data/_data')
SITES = ['nthngworks.dev', 'fps-habbo.com', 'skript.nthngworks.dev']
INTERVAL = 15

def command(*args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=10, check=True)
    return result.stdout

def atomic(name, value):
    target = DATA / 'public' / name
    temp = target.with_suffix('.tmp')
    temp.write_text(json.dumps(value, separators=(',', ':'), allow_nan=False))
    temp.chmod(0o644)
    temp.replace(target)

def host_raw():
    cpu = list(map(int, Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
    memory = {line.split(':')[0]: int(line.split()[1]) * 1024 for line in Path('/proc/meminfo').read_text().splitlines()}
    interfaces = [line.split()[0] for line in Path('/proc/net/route').read_text().splitlines()[1:] if line.split()[1] == '00000000']
    network = [0, 0]
    for line in Path('/proc/net/dev').read_text().splitlines()[2:]:
        interface, values = line.split(':')
        if interface.strip() in interfaces:
            fields = list(map(int, values.split()))
            network[0] += fields[0]
            network[1] += fields[8]
    disk = shutil.disk_usage('/')
    return {'cpu_total': sum(cpu), 'cpu_idle': cpu[3] + cpu[4], 'mem_total': memory['MemTotal'],
            'mem_used': memory['MemTotal'] - memory['MemAvailable'], 'swap_total': memory['SwapTotal'],
            'swap_used': memory['SwapTotal'] - memory['SwapFree'], 'disk_total': disk.total,
            'disk_used': disk.used, 'network': network, 'uptime': float(Path('/proc/uptime').read_text().split()[0]),
            'load': list(os.getloadavg()), 'cores': os.cpu_count(), 'hostname': socket.gethostname()}

def host_metrics(raw, previous, elapsed):
    total = raw['cpu_total'] - previous['cpu_total'] if previous else 0
    cpu = max(0, min(100, 100 * (1 - (raw['cpu_idle'] - previous['cpu_idle']) / total))) if total > 0 else None
    return {**{k: v for k, v in raw.items() if k not in ('cpu_total', 'cpu_idle', 'network')},
            'cpu': cpu, 'memory': round(raw['mem_used'] / raw['mem_total'] * 100, 2),
            'disk': round(raw['disk_used'] / raw['disk_total'] * 100, 2),
            'rx': max(0, (raw['network'][0] - previous['network'][0]) / elapsed) if previous else None,
            'tx': max(0, (raw['network'][1] - previous['network'][1]) / elapsed) if previous else None,
            'rx_total': raw['network'][0], 'tx_total': raw['network'][1]}

def containers():
    rows = [json.loads(line) for line in command('docker', 'ps', '-a', '--format', '{{json .}}').splitlines()]
    stats = {r['Name']: r for r in (json.loads(line) for line in command('docker', 'stats', '--no-stream', '--format', '{{json .}}').splitlines())}
    persistent, jobs = [], 0
    for row in rows:
        if row['Names'].startswith('skript-check-'):
            jobs += row['State'] == 'running'
            continue
        stat = stats.get(row['Names'], {})
        persistent.append({'name': row['Names'], 'state': row['State'], 'status': row['Status'],
                           'image': row['Image'], 'cpu': float(stat['CPUPerc'].rstrip('%')) if stat.get('CPUPerc') else None,
                           'memory': stat.get('MemUsage'), 'memory_pct': float(stat['MemPerc'].rstrip('%')) if stat.get('MemPerc') else None,
                           'network': stat.get('NetIO'), 'pids': stat.get('PIDs')})
    return sorted(persistent, key=lambda x: (x['state'] == 'running', x['name'])), jobs

def check_site(host):
    started = time.monotonic()
    try:
        request = urllib.request.Request('https://' + host + '/', method='HEAD', headers={'User-Agent': 'NthngMonitor/1.0'})
        with urllib.request.urlopen(request, timeout=5) as response:
            code = response.status
        return {'host': host, 'ok': 200 <= code < 400, 'code': code, 'ms': round((time.monotonic() - started) * 1000), 'checked_at': time.time()}
    except Exception as error:
        return {'host': host, 'ok': False, 'code': getattr(error, 'code', None), 'ms': round((time.monotonic() - started) * 1000),
                'checked_at': time.time(), 'error': type(error).__name__}

def redact(text):
    text = re.sub(r'\x1b\[[0-9;]*[a-zA-Z]', '', text)
    text = re.sub(r'(?i)((?:authorization|proxy-authorization)[\s"\x27:=]+)(?:basic|bearer)\s+[a-z0-9._~+/-]+=*', r'\1[redacted]', text)
    text = re.sub(r'(?i)(bearer\s+)[a-z0-9._~+/-]+', r'\1[redacted]', text)
    text = re.sub(r'(?i)((?:password|passwd|secret|token|api[_-]?key|authorization|cookie)[\s"\x27:=]+)[^\s,;}]+', r'\1[redacted]', text)
    text = re.sub(r'(https?://[^\s?]+)\?[^\s]+', r'\1?[redacted]', text)
    return '\n'.join(line[:600] for line in text.splitlines()[-25:])[-12000:]

def ingest_traffic(db):
    for path in LOGS.glob('nthng-monitor-*.jsonl'):
        info = path.stat()
        key = str(path)
        saved = db.execute('select inode,offset from cursors where path=?', (key,)).fetchone()
        offset = saved[1] if saved and saved[0] == info.st_ino and saved[1] <= info.st_size else 0
        with path.open('rb') as stream:
            stream.seek(offset)
            for _ in range(50000):
                position = stream.tell()
                line = stream.readline()
                if not line or not line.endswith(b'\n'):
                    stream.seek(position)
                    break
                try:
                    entry = json.loads(line)
                    host = entry.get('request', {}).get('host', '').split(':')[0]
                    if host in SITES:
                        uri = entry.get('request', {}).get('uri', '/')
                        if uri.startswith('/status'):
                            continue
                        db.execute('insert into traffic values(?,?,?,?,?,?)', (entry['ts'], host, uri.split('?')[0][:200], entry.get('status', 0), entry.get('duration', 0) * 1000, entry.get('size', 0)))
                except (ValueError, KeyError, TypeError):
                    pass
            offset = stream.tell()
        db.execute('insert or replace into cursors values(?,?,?)', (key, info.st_ino, offset))

def traffic_summary(db, now):
    cutoff = now - 86400
    result = {}
    for host in SITES:
        row = db.execute('select count(*),coalesce(sum(status>=500),0),coalesce(sum(status>=400 and status<500),0),coalesce(avg(ms),0),coalesce(sum(bytes),0) from traffic where host=? and ts>?', (host, cutoff)).fetchone()
        paths = db.execute('select path,count(*) from traffic where host=? and ts>? group by path order by count(*) desc limit 5', (host, cutoff)).fetchall()
        result[host] = dict(zip(['requests', 'errors', 'client_errors', 'average_ms', 'bytes'], row)) | {'paths': paths}
    return result

def main():
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / 'public').mkdir(exist_ok=True, mode=0o755)
    db = sqlite3.connect(DATA / 'history.sqlite')
    (DATA / 'history.sqlite').chmod(0o600)
    db.executescript('''create table if not exists samples(ts real,cpu real,memory real,disk real,rx real,tx real);
      create index if not exists sample_time on samples(ts);
      create table if not exists traffic(ts real,host text,path text,status int,ms real,bytes int);
      create index if not exists traffic_time on traffic(ts);
      create table if not exists cursors(path text primary key,inode int,offset int);
      create table if not exists checks(ts real,host text,ok int,ms real);
      create index if not exists checks_time on checks(ts);
      create table if not exists settings(key text primary key,value text);''')
    db.execute("insert or ignore into settings values('started',?)", (str(time.time()),))
    db.commit()
    started = float(db.execute("select value from settings where key='started'").fetchone()[0])
    previous, last_clock, last_slow, sites, logs = None, time.monotonic(), 0, [], {}
    while True:
        clock, now = time.monotonic(), time.time()
        errors = []
        try:
            raw = host_raw()
            host = host_metrics(raw, previous, max(1, clock - last_clock))
            previous, last_clock = raw, clock
            db.execute('insert into samples values(?,?,?,?,?,?)', (now, host['cpu'], host['memory'], host['disk'], host['rx'], host['tx']))
            try:
                items, jobs = containers()
            except Exception as error:
                items, jobs = [], 0
                errors.append('Container metrics unavailable: ' + type(error).__name__)
            if now - last_slow >= 60:
                with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
                    sites = list(pool.map(check_site, SITES))
                for site in sites:
                    db.execute('insert into checks values(?,?,?,?)', (site['checked_at'], site['host'], site['ok'], site['ms']))
                for item in items:
                    try:
                        output = subprocess.run(['docker', 'logs', '--tail', '25', '--timestamps', item['name']], capture_output=True, text=True, timeout=3)
                        lines = sorted((output.stdout + output.stderr).splitlines())[-25:]
                        logs[item['name']] = {'updated_at': now, 'text': redact('\n'.join(lines))}
                    except Exception:
                        logs[item['name']] = {'updated_at': now, 'text': 'Logs unavailable for this container.'}
                logs = {name: data for name, data in logs.items() if name in {item['name'] for item in items}}
                atomic('logs.json', logs)
                ingest_traffic(db)
                for table in ('samples', 'traffic', 'checks'):
                    db.execute(f'delete from {table} where ts<?', (now - 86400,))
                last_slow = now
            for site in sites:
                values = db.execute('select count(*),sum(ok) from checks where host=? and ts>?', (site['host'], now - 86400)).fetchone()
                site['checks'] = values[0]
                site['availability'] = round(values[1] / values[0] * 100, 2) if values[0] else None
            db.commit()
            history = [dict(zip(['ts', 'cpu', 'memory', 'disk', 'rx', 'tx'], row)) for row in db.execute('select max(ts),avg(cpu),avg(memory),max(disk),avg(rx),avg(tx) from samples where ts>? group by cast(ts/60 as integer) order by ts', (now - 86400,))]
            atomic('snapshot.json', {'updated_at': now, 'started_at': started, 'interval': INTERVAL, 'host': host,
                   'containers': items, 'active_jobs': jobs, 'sites': sites, 'history': history,
                   'traffic': traffic_summary(db, now), 'errors': errors})
        except Exception as error:
            print('Collection failed: ' + type(error).__name__ + ': ' + str(error), flush=True)
        time.sleep(max(1, INTERVAL - (time.monotonic() - clock)))

if __name__ == '__main__':
    main()
