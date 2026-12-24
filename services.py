"""Three linked HTTP services. Run inside the lab or as individual containers."""
import http.client
import json
import os
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

NAMES = ("storage", "orders", "gateway")


def call(address, path="/health", key=None):
    conn = http.client.HTTPConnection(address, timeout=0.8)
    try:
        if key:
            conn.request("POST", path, body=b"", headers={"X-Lab-Key": key})
        else:
            conn.request("GET", path)
        return json.loads(conn.getresponse().read())["status"]
    except (OSError, ValueError, KeyError, http.client.HTTPException):
        return "Unreachable"
    finally:
        conn.close()


class Service(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status):
        self.send_response(200 if status == "Healthy" else 503)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"status": status}).encode())

    def do_GET(self):
        if self.path != "/health":
            return self.send_error(404)
        if self.server.failed:
            return self.reply("Offline")
        if self.server.dependency and call(self.server.dependency) != "Healthy":
            return self.reply("Degraded")
        self.reply("Healthy")

    def do_POST(self):
        if (self.path not in ("/fail", "/restore") or
                not secrets.compare_digest(self.headers.get("X-Lab-Key", ""), self.server.key)):
            return self.send_error(403)
        self.server.failed = self.path == "/fail"
        self.do_GET_health()

    def do_GET_health(self):
        self.path = "/health"
        self.do_GET()


def make_server(address, dependency, key):
    server = ThreadingHTTPServer(address, Service)
    server.dependency = dependency
    server.key = key
    server.failed = False
    return server


class Lab:
    def __init__(self, docker=False):
        self.mode = "Docker" if docker else "Local Python"
        self.servers = []
        self.key = os.environ["CM_LAB_KEY"] if docker else secrets.token_hex(24)
        self.addresses = {}
        self.deadlines = {}
        self.states = {}
        self.auto = True
        for index, name in enumerate(NAMES):
            if docker:
                self.addresses[name] = f"127.0.0.1:{18101+index}"
            else:
                dependency = self.addresses.get(NAMES[index-1])
                server = make_server(("127.0.0.1", 0), dependency, self.key)
                self.servers.append(server)
                threading.Thread(target=server.serve_forever, daemon=True).start()
                self.addresses[name] = f"127.0.0.1:{server.server_port}"
        self.check(lambda message: None)

    def action(self, command, log):
        if command == "lab-toggle":
            self.auto = not self.auto
            log("Service recovery " + ("enabled" if self.auto else "paused"))
        else:
            operation, name = command.split("-")
            call(self.addresses[name], "/" + operation, self.key)
        self.check(log)

    def check(self, log):
        for name, address in self.addresses.items():
            state = call(address)
            now = time.monotonic()
            if state == "Offline":
                deadline = self.deadlines.setdefault(name, now + 10)
                if self.auto and now >= deadline:
                    state = call(address, "/restore", self.key)
                    self.deadlines.pop(name)
            else:
                self.deadlines.pop(name, None)
            if state != self.states.get(name):
                log(name.title() + " • " + state)
            self.states[name] = state

    def close(self):
        for server in self.servers:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    with make_server(("0.0.0.0", 8080), os.getenv("DEPENDENCY"), os.environ["CM_LAB_KEY"]) as api:
        api.serve_forever()
