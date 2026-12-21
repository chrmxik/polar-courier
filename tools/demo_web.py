"""Loopback-only classroom demo. Run only the fixed web build targets."""
import json
import shutil
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = ['build/vm.wasm.o', 'build/vm.wasm', 'build/data.js', 'dist/play.html']
SOURCES = ['Makefile', 'src/vm.c', 'game/rules.relay', 'game/levels.json',
           'tools/assemble.py', 'tools/link_wasm.py', 'tools/package_web.py',
           'web/index.html', 'web/game.js', 'web/style.css']


class Demo(BaseHTTPRequestHandler):
    def reply(self, body, mime='text/html', status=200):
        self.send_response(status)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'SAMEORIGIN')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/':
            self.reply((ROOT / 'web/demo.html').read_bytes())
        elif self.path == '/play' and self.server.step == 4:
            self.reply((self.server.work / TARGETS[-1]).read_bytes())
        elif self.path[1:] in SOURCES:
            self.reply((ROOT / self.path[1:]).read_bytes(), 'text/plain')
        else:
            self.send_error(404)

    def do_POST(self):
        if (self.headers.get('Origin') != self.server.url or
                self.headers.get('X-Polar-Demo') != '1'):
            return self.send_error(403)
        if self.path == '/start':
            self.server.step = 0
            self.server.work = Path(tempfile.mkdtemp(dir=self.server.base))
            for name in SOURCES:
                dest = self.server.work / name
                dest.parent.mkdir(exist_ok=True)
                shutil.copyfile(ROOT / name, dest)
            return self.reply(json.dumps(dict(folder=self.server.work.name)).encode(), 'application/json')
        i = self.server.step
        if not 0 <= i < len(TARGETS) or self.path != '/step/' + str(i):
            return self.send_error(409)
        target = TARGETS[i]
        work = self.server.work
        proc = subprocess.run(['make', target], cwd=work, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, timeout=60)
        print(proc.stdout, flush=True)
        if proc.returncode or not (work / target).is_file():
            return self.reply(proc.stdout.encode(), 'text/plain', 500)
        self.server.step += 1
        self.reply(json.dumps(dict(log=proc.stdout, file=target, size=(work / target).stat().st_size)).encode(), 'application/json')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as base, HTTPServer(('127.0.0.1', 8765), Demo) as server:
        server.url = 'http://127.0.0.1:8765'
        server.base, server.step = base, -1
        print(server.url, '  Ctrl+C to stop')
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
