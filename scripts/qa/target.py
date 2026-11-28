"""Controlled local target: no proxying or access to external services.

Rotas:
  /          resposta rápida (~30 ms)
  /slow      resposta lenta (~400 ms)
  /error     sempre HTTP 503
  /capacity  serviço com capacidade real limitada: 8 trabalhadores de 25 ms.
             Acima de 8 requisições simultâneas as demais esperam na fila,
             então a latência cresce com a carga (degradação real, não sorteada).
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import time

CAPACITY_WORKERS = threading.BoundedSemaphore(8)
CAPACITY_SERVICE_SECONDS = 0.025


class Target(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/capacity':
            with CAPACITY_WORKERS:
                time.sleep(CAPACITY_SERVICE_SECONDS)
        else:
            time.sleep(0.4 if self.path == '/slow' else 0.03)
        self.send_response(503 if self.path == '/error' else 200)
        self.end_headers()
        self.wfile.write(b'LoadForge isolated QA target')

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 256


if __name__ == '__main__':
    Server(('0.0.0.0', 8080), Target).serve_forever()
