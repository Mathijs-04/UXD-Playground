"""Barebones local audio browser. Serves only files inside Audio/, on this PC only.
Run from the project root:  python -I tools/browser/server.py   then open http://localhost:8770"""
import json, os, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.realpath(os.path.join(HERE, '..', '..', 'Audio'))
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
        if path.startswith('/audio/'):
            full = os.path.realpath(os.path.join(AUDIO, path[len('/audio/'):]))
            if full.startswith(AUDIO + os.sep) and os.path.isfile(full) and os.path.splitext(full)[1].lower() in EXT:
                return self.send(200, open(full, 'rb').read(), EXT[os.path.splitext(full)[1].lower()])
        self.send(404, b'not found')

if __name__ == '__main__':
    print(f'Audio browser on http://localhost:{PORT} (serving {AUDIO})', flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
