from __future__ import annotations

import argparse
import json
import mimetypes
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from engine import InputError, VERSION, load_engine

ROOT = Path(__file__).resolve().parent
WEB = ROOT / 'web'
ENGINE = load_engine()


class ApplicationHandler(BaseHTTPRequestHandler):
    server_version = 'CarbonEvidencePathway/' + VERSION

    def send_json(self, value, status=200):
        body = json.dumps(value, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        route = urlparse(self.path).path
        if route == '/api/health':
            return self.send_json({'status': 'ok', 'version': VERSION})
        if route == '/api/metadata':
            return self.send_json(ENGINE.metadata())
        relative = 'index.html' if route == '/' else unquote(route.lstrip('/'))
        candidate = (WEB / relative).resolve()
        if not candidate.is_relative_to(WEB.resolve()):
            return self.send_error(403)
        if not candidate.is_file():
            return self.send_error(404)
        body = candidate.read_bytes()
        self.send_response(200)
        content_type = mimetypes.guess_type(candidate.name)[0] or 'application/octet-stream'
        self.send_header('Content-Type', content_type + ('; charset=utf-8' if content_type.startswith('text/') else ''))
        self.send_header('Content-Length', str(len(body)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if urlparse(self.path).path != '/api/evaluate':
            return self.send_error(404)
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 1_000_000:
                raise InputError('Request body must be between 1 byte and 1 MB')
            payload = json.loads(self.rfile.read(length).decode('utf-8'))
            self.send_json(ENGINE.evaluate(payload))
        except (InputError, ValueError, UnicodeDecodeError) as exc:
            self.send_json({'error': str(exc)}, 400)
        except Exception:
            self.send_json({'error': 'Internal error; check the local server log.'}, 500)
            raise


def main():
    parser = argparse.ArgumentParser(description='Building-carbon rule and evidence preparation tool')
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', default=8765, type=int)
    parser.add_argument('--open-browser', action='store_true', help='Open the local interface after the server starts.')
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), ApplicationHandler)
    print(f'Carbon Evidence Pathway: http://{args.host}:{args.port}', flush=True)
    if args.open_browser:
        webbrowser.open(f'http://127.0.0.1:{server.server_port}')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
