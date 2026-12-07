"""Serves the project folder on http://localhost:8780 for the V2 admin page (open /app/).

Python's own http.server takes file types from the Windows registry, which can serve .js as text/plain and
break JavaScript modules. This sets the types explicitly. Only listens on this computer.
Run from the project root: python -I tools/serve.py
"""
import http.server, os, socketserver

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PORT = 8780
TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
         '.json': 'application/json', '.ogg': 'audio/ogg', '.md': 'text/plain; charset=utf-8', '.svg': 'image/svg+xml'}


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def send_head(self):
        if any(part.startswith('.') for part in self.path.split('?')[0].split('/')):   # no .git or .claude
            self.send_error(404); return None
        if self.path in ('/', '/index.html'):                                            # the admin page is the start page
            self.send_response(302); self.send_header('Location', '/app/'); self.end_headers(); return None
        return super().send_head()
    def guess_type(self, path): return TYPES.get(os.path.splitext(path)[1].lower(), 'application/octet-stream')
    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()
    def log_message(self, fmt, *args): pass


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == '__main__':
    with Server(('127.0.0.1', PORT), Handler) as s:
        print(f'Serving {ROOT} on http://localhost:{PORT}/app/', flush=True)
        s.serve_forever()
