"""Barebones local audio browser. Serves only files inside Audio/, on this PC only.
Run from the project root:  python -I tools/browser/server.py   then open http://localhost:8770"""
import json, os, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.realpath(os.path.join(HERE, '..', '..', 'Audio'))
CANDS = os.path.realpath(os.path.join(HERE, '..', '..', 'Audio-candidates'))   # sounds waiting for a listen, with Keep / Reject
EXT = {'.ogg': 'audio/ogg', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.flac': 'audio/flac'}
PORT = 8770

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def send(self, code, body=b'', mime='text/plain'):
        self.send_response(code); self.send_header('Content-Type', mime); self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        path = urllib.parse.unquote(self.path.split('?')[0])
        if path == '/':
            return self.send(200, open(os.path.join(HERE, 'index.html'), 'rb').read(), 'text/html; charset=utf-8')
        if path == '/api/files':  # read fresh each time, so new files appear on reload
            files = sorted(os.path.relpath(os.path.join(d, f), AUDIO).replace(os.sep, '/')
                           for d, _, fs in os.walk(AUDIO) for f in fs if os.path.splitext(f)[1].lower() in EXT)
            return self.send(200, json.dumps(files).encode(), 'application/json')
        if path == '/api/candidates':
            meta = os.path.join(CANDS, 'candidates.json'); picks = os.path.join(CANDS, 'picks.json')
            body = {'candidates': json.load(open(meta, encoding='utf8')) if os.path.exists(meta) else [],
                    'picks': json.load(open(picks, encoding='utf8')) if os.path.exists(picks) else {}}
            return self.send(200, json.dumps(body).encode(), 'application/json')
        for prefix, root in (('/audio/', AUDIO), ('/candidates/', CANDS)):
            if path.startswith(prefix):
                full = os.path.realpath(os.path.join(root, path[len(prefix):]))
                if full.startswith(root + os.sep) and os.path.isfile(full) and os.path.splitext(full)[1].lower() in EXT:
                    return self.send(200, open(full, 'rb').read(), EXT[os.path.splitext(full)[1].lower()])
        self.send(404, b'not found')
    def do_POST(self):
        # only from this page: local host, JSON body, and a file that is in the candidate list
        if self.headers.get('Host') not in (f'localhost:{PORT}', f'127.0.0.1:{PORT}') or not self.headers.get('Content-Type', '').startswith('application/json') or self.path != '/api/pick':
            return self.send(403, b'forbidden')
        d = json.loads(self.rfile.read(min(int(self.headers.get('Content-Length') or 0), 2000)) or b'{}')
        meta = os.path.join(CANDS, 'candidates.json'); picks = os.path.join(CANDS, 'picks.json')
        known = {c['file'] for c in json.load(open(meta, encoding='utf8'))} if os.path.exists(meta) else set()
        if d.get('file') not in known or d.get('choice') not in ('keep', 'reject', None): return self.send(400, b'bad request')
        p = json.load(open(picks, encoding='utf8')) if os.path.exists(picks) else {}
        if d['choice']: p[d['file']] = d['choice']
        else: p.pop(d['file'], None)
        json.dump(p, open(picks, 'w', encoding='utf8'), indent=1)
        self.send(200, b'ok')

if __name__ == '__main__':
    print(f'Audio browser on http://localhost:{PORT} (serving {AUDIO})', flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
