import csv
import json
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from engine import demo, parse, simulate


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, mime='application/json', status=200):
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != '/':
            return self.send_error(404)
        self.reply(Path(__file__).with_name('index.html').read_bytes(),'text/html')

    def do_POST(self):
        if self.path != '/scan' or self.headers.get('Content-Type') != 'application/json':
            return self.send_error(400)
        try:
            n = int(self.headers['Content-Length'])
            if not 0 < n <= 5000000:
                raise ValueError('Maximum request size is 5 MB')
            data = json.loads(self.rfile.read(n))
            universe = parse(data['csv']) if data['csv'] else demo()
            config = [int(data[k]) for k in ('fast','slow','bps')]
            results = {s:dict(kind=k,sector=t,**simulate(rows,*config))
                       for s,(k,t,rows) in universe.items()}
            self.reply(json.dumps(results,allow_nan=False).encode())
        except (KeyError,TypeError,ValueError,OverflowError,AttributeError, csv.Error) as e:
            self.reply(json.dumps({'error':str(e)}).encode(),status=400)


if __name__ == '__main__':
    print('Open http://127.0.0.1:8765', flush=True)
    ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
