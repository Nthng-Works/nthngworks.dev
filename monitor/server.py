"""Unprivileged read-only web server, reachable only on the Docker network."""
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

ROOT = Path(__file__).parent
DATA = Path('/data')

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        try:
            if url.path in ('/', '/index.html'):
                body, kind = (ROOT / 'index.html').read_bytes(), 'text/html; charset=utf-8'
            elif url.path == '/api/metrics':
                body, kind = (DATA / 'snapshot.json').read_bytes(), 'application/json'
            elif url.path == '/api/logs':
                logs = json.loads((DATA / 'logs.json').read_text())
                name = parse_qs(url.query).get('container', [''])[0]
                if name not in logs:
                    self.send_error(404)
                    return
                body, kind = json.dumps(logs[name]).encode(), 'application/json'
            else:
                self.send_error(404)
                return
        except (FileNotFoundError, json.JSONDecodeError):
            self.send_error(503, 'Metrics are warming up. Retry shortly.')
            return
        self.send_response(200)
        self.send_header('Content-Type', kind)
        self.send_header('Cache-Control', 'private, no-store, max-age=0')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        if 'gzip' in self.headers.get('Accept-Encoding', ''):
            body = gzip.compress(body)
            self.send_header('Content-Encoding', 'gzip')
            self.send_header('Vary', 'Accept-Encoding')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0', 9120), Handler).serve_forever()
