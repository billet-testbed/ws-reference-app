"""The demo's api: a login form, a session kept in valkey, and a page only a signed-in user sees."""

import hashlib
import hmac
import html
import secrets
import urllib.parse
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from common import database, valkey

SESSION_TTL = 3600

LOGIN_PAGE = """<!doctype html>
<title>Sign in</title>
<h1>Sign in</h1>
<form method="post" action="/login">
  <label>User <input name="username"></label>
  <label>Password <input name="password" type="password"></label>
  <button>Sign in</button>
</form>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/healthz":
            return self.healthz()
        if self.path == "/login":
            return self.send(200, LOGIN_PAGE)
        if self.path == "/":
            user = self.user()
            if user is None:
                return self.redirect("/login")
            return self.send(200, "<!doctype html><title>Home</title><p>Signed in as <b>%s</b></p>"
                             % html.escape(user))
        return self.send(404, "not found")

    def do_POST(self):
        if self.path != "/login":
            return self.send(404, "not found")
        length = int(self.headers.get("Content-Length") or 0)
        form = urllib.parse.parse_qs(self.rfile.read(length).decode())
        name = form.get("username", [""])[0]
        password = form.get("password", [""])[0]
        if not self.verify(name, password):
            return self.send(401, LOGIN_PAGE.replace("<h1>Sign in</h1>", "<h1>Sign in</h1><p>Wrong user or password</p>"))
        session = secrets.token_hex(24)
        valkey("SET", "session:" + session, name, "EX", SESSION_TTL)
        self.send_response(303)
        self.send_header("Location", "/")
        self.send_header("Set-Cookie", "session=%s; Path=/; HttpOnly; SameSite=Lax" % session)
        self.end_headers()

    def healthz(self):
        try:
            db = database()
            db.run("SELECT 1")
            db.close()
            if valkey("PING") != "PONG":
                raise RuntimeError("valkey")
        except Exception:
            return self.send(503, "unhealthy")
        return self.send(200, "ok")

    def verify(self, name, password):
        db = database()
        rows = db.run("SELECT salt, digest FROM users WHERE name = :n", n=name)
        db.close()
        if not rows:
            return False
        salt, digest = rows[0]
        return hmac.compare_digest(hashlib.sha256((salt + password).encode()).hexdigest(), digest)

    def user(self):
        cookie = SimpleCookie(self.headers.get("Cookie") or "")
        if "session" not in cookie:
            return None
        return valkey("GET", "session:" + cookie["session"].value)

    def redirect(self, where):
        self.send_response(303)
        self.send_header("Location", where)
        self.end_headers()

    def send(self, status, body):
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 3000), Handler).serve_forever()
