import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .abci import Application, start_abci
from .send_to_cometbft import send_to_cometbft
from .service import Conflict

application = Application()
page = Path(__file__).with_name("index.html").read_bytes()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        """Получить страницу для мутаций или содержимое документа"""
        path = self.path.partition("?")[0]
        if path == "/":
            return self.send_body(200, "text/html; charset=utf-8", page)
        if path == "/api/v1/document":
            return self.send_json(200, application.state.document.asdict())
        self.send_error(404)

    def do_POST(self):
        """Сделать правку в документе"""
        if self.path.partition("?")[0] != "/api/v1/document":
            return self.send_error(404)
        try:
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            tx = application.state.prepare(data["text"], data["baseVersion"])
            code = send_to_cometbft(tx)
            if code == 409:
                raise Conflict
        except Conflict:
            return self.send_json(409, {
                "message": "Версия устарела. Скопируйте свои правки и нажмите «Обновить».",
                **application.state.document.asdict(),
            })
        except Exception:
            return self.send_json(500, {"message": "Не удалось подтвердить правку"})

        if code:
            return self.send_json(500, {"message": "Ошибка выполнения правки"})
        self.send_json(200, application.state.document.asdict())

    def send_json(self, status, data):
        self.send_body(status, "application/json", json.dumps(data).encode())

    def send_body(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    server = start_abci(application)
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
