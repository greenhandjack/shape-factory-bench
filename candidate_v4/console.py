"""Local practice desk. Use exactly the PNG and notices returned by the MCP host."""
import base64
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import threading
import webbrowser

from text_dispatch import ShiftGame

HERE = Path(__file__).resolve().parent


class Practice:
    def __init__(self):
        self.begin()

    def begin(self):
        self.host = ShiftGame("shift-dispatch-v4-rebook")
        self.log = []
        self.report = None
        self.action({"op": "observe"})

    def finish(self):
        score, _ = self.host.finish()
        self.report = dict(submitted=self.host.closed, passed=score["passed"],
                           initial=score["initial_pass"], guaranteed=score["guaranteed"],
                           quotes={q: dict(valid=r["valid"], amount=r["guaranteed"],
                                           changes=r["changes"], passed=r["passed"])
                                   for q,r in score["quotes"].items()})

    def view(self):
        return dict(image=self.last, history=self.log, summary=self.report,
                    remaining=self.host.cap-len(self.log))

    def action(self, req):
        if req == {"op":"new"}:
            self.begin()
        elif self.report is None:
            row, img = self.host.act(req)
            self.log.append(dict(request=req, message=row["result"]))
            self.last = base64.b64encode(img).decode("ascii")
            if self.host.closed or len(self.log) >= self.host.cap:
                self.finish()
        return self.view()


class Desk(BaseHTTPRequestHandler):
    def reply(self,data,mime="application/json"):
        self.send_response(200)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path=="/":
            return self.reply((HERE/"console.html").read_bytes(),"text/html")
        if self.path=="/rules":
            return self.reply(self.server.session.host.rules.encode(),"text/plain")
        if self.path=="/desk":
            return self.reply(json.dumps(self.server.session.view()).encode())
        self.send_error(404)

    def do_POST(self):
        if self.path!="/action":
            return self.send_error(404)
        if self.headers.get("Origin",self.server.origin)!=self.server.origin:
            return self.send_error(403)
        if self.headers.get_content_type()!="application/json":
            return self.send_error(415)
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 1<=n<=4096:
                raise ValueError()
            req=json.loads(self.rfile.read(n))
            if not isinstance(req,dict) or not isinstance(req.get("op"),str):
                raise ValueError()
        except (ValueError,RecursionError):
            return self.send_error(400)
        self.reply(json.dumps(self.server.session.action(req)).encode())

    def log_message(self,*args):
        pass


def serve(port=0,open_browser=True):
    with HTTPServer(("127.0.0.1",port),Desk) as http:
        http.session=Practice()
        http.origin=f"http://127.0.0.1:{http.server_port}"
        print(http.origin,flush=True)
        if open_browser:
            threading.Timer(.3,webbrowser.open,args=(http.origin,)).start()
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
