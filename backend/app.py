from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

try:
    from .factory import FactoryError, create_run
    from .rewrites import load_profile
    from .storage import BASE_DIR, load_run, list_runs
except ImportError:  # pragma: no cover - script execution fallback
    from factory import FactoryError, create_run
    from rewrites import load_profile
    from storage import BASE_DIR, load_run, list_runs

FRONTEND_DIR = os.path.join(BASE_DIR, 'frontend')


class AppHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if path == '/api/health':
            return self.send_json({'ok': True, 'service': 'migration-factory'})
        if path == '/api/profile':
            return self.send_json(load_profile(BASE_DIR, 'openai_to_gemma'))
        if path == '/api/runs':
            runs = [
                {
                    'run_id': run['run_id'],
                    'created_at': run['created_at'],
                    'source_repo': run['source_repo'],
                    'migration_branch': run['migration_branch'],
                    'status': run['status'],
                    'summary': run['summary'],
                }
                for run in list_runs()
            ]
            return self.send_json(runs)
        if path.startswith('/api/runs/'):
            run_id = path.split('/')[-1]
            run = load_run(run_id)
            if not run:
                return self.send_json({'error': 'Run not found'}, status=HTTPStatus.NOT_FOUND)
            return self.send_json(run)
        return self.serve_frontend(path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != '/api/runs':
            return self.send_json({'error': 'Not found'}, status=HTTPStatus.NOT_FOUND)
        length = int(self.headers.get('Content-Length', '0'))
        raw = self.rfile.read(length).decode('utf-8') if length else '{}'
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            return self.send_json({'error': 'Invalid JSON body'}, status=HTTPStatus.BAD_REQUEST)
        try:
            run = create_run(payload)
        except FactoryError as exc:
            return self.send_json({'error': str(exc)}, status=HTTPStatus.BAD_REQUEST)
        except Exception as exc:
            return self.send_json({'error': f'Unexpected server error: {exc}'}, status=HTTPStatus.INTERNAL_SERVER_ERROR)
        return self.send_json(run, status=HTTPStatus.CREATED)

    def serve_frontend(self, path: str) -> None:
        asset = 'index.html' if path in {'/', ''} else path.lstrip('/')
        file_path = os.path.join(FRONTEND_DIR, asset)
        if not os.path.isfile(file_path):
            file_path = os.path.join(FRONTEND_DIR, 'index.html')
        try:
            with open(file_path, 'rb') as fh:
                data = fh.read()
        except OSError:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        self.send_response(HTTPStatus.OK)
        self.send_header('Content-Type', content_type(file_path))
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, payload, status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = json.dumps(payload).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)



def content_type(path: str) -> str:
    if path.endswith('.css'):
        return 'text/css; charset=utf-8'
    if path.endswith('.js'):
        return 'application/javascript; charset=utf-8'
    if path.endswith('.json'):
        return 'application/json; charset=utf-8'
    return 'text/html; charset=utf-8'


if __name__ == '__main__':
    port = int(os.environ.get('PORT', '8765'))
    server = ThreadingHTTPServer(('127.0.0.1', port), AppHandler)
    print(f'Migration Factory listening on http://127.0.0.1:{port}')
    server.serve_forever()
