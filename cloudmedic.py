"""CloudMedic local lab. Run with python cloudmedic.py."""
import json
import multiprocessing as mp
import sys
import threading
import time
import webbrowser
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import psutil
from detector import Detector
from diagnosis import Challenge
from forecast import Forecast
from replay import Recorder
from advisor import advise
from twin import Experiment, compare
from services import Lab, NAMES


def worker(channel):
    """Small independent service. The parent checks that it can answer requests."""
    try:
        while True:
            if channel.recv() == "ping":
                channel.send("pong")
    except (EOFError, OSError):
        pass


class Monitor:
    def __init__(self, docker=False):
        self.lab = Lab(docker)
        self.challenge = Challenge()
        self.forecast = Forecast()
        self.recorder = Recorder()
        self.experiment = Experiment()
        self.lock = threading.Lock()
        self.events = deque(maxlen=40)
        self.samples = deque(maxlen=60)
        self.detector = Detector()
        self.auto = True
        self.recoveries = 0
        self.last = None
        self.down_since = None
        self.status = "Starting"
        self.start()

    def log(self, message):
        self.events.appendleft([datetime.now().strftime("%H:%M:%S"), message])

    def start(self):
        self.pipe, child = mp.Pipe()
        self.process = mp.get_context("spawn").Process(target=worker, args=(child,), daemon=True)
        self.process.start()
        child.close()
        self.attempt = time.monotonic()
        self.status = "Starting"
        self.log("Started demo worker • PID " + str(self.process.pid))

    def stop(self):
        if self.process.is_alive():
            self.process.terminate()
        self.process.join(timeout=1)
        self.pipe.close()

    def action(self, command):
        with self.lock:
            if command == "compare":
                self.experiment.freeze(self.lab.states)
                return
            if command == "stop" and self.status == "Healthy":
                self.stop()
                self.log("Demo failure triggered by user")
                self.check()
            elif command == "recover" and self.status == "Offline":
                self.stop()
                self.start()
                self.check()
            elif command.startswith("quiz-"):
                self.challenge.action(command[5:], self.lab.states)
            elif "-" in command:
                self.lab.action(command, self.log)
            elif command == "growth":
                self.forecast.simulate()
            elif command == "demo":
                event = self.detector.simulate()
                if event:
                    self.log(event)
            elif command == "reset":
                self.detector = Detector()
                self.log("Learning new baseline")
            elif command == "toggle":
                self.auto = not self.auto
                self.log("Automatic recovery " + ("enabled" if self.auto else "paused"))

            self.experiment.observe(self.lab.states, command)
            self.record()

    def record(self):
        self.recorder.capture(self.lab.states, self.status, self.samples[-1] if self.samples else [])

    def check(self):
        # Confirm a real response before declaring recovery successful.
        alive = False
        if self.process.is_alive():
            try:
                self.pipe.send("ping")
                alive = self.pipe.poll(0.6) and self.pipe.recv() == "pong"
            except (EOFError, OSError):
                pass
        now = time.monotonic()
        if alive:
            if self.down_since is not None:
                self.last = round(now - self.down_since, 2)
                self.recoveries += 1
                self.log(f"Recovery verified in {self.last} s • heartbeat received")
                self.down_since = None
            elif self.status != "Healthy":
                self.log("Heartbeat verified")
            self.status = "Healthy"
        elif self.status != "Offline":
            self.status = "Offline"
            if self.down_since is None:
                self.down_since = now
            self.log("No heartbeat • worker stopped or unresponsive")
        elif self.auto and now - max(self.down_since, self.attempt) >= 5:
            self.log("Automatic restart requested")
            self.stop()
            self.start()
            self.check()

    def run(self, done):
        psutil.cpu_percent()
        while not done.wait(1):
            sample = [psutil.cpu_percent(), psutil.virtual_memory().percent]
            with self.lock:
                self.forecast.observe(sample)
                self.lab.check(self.log)
                self.experiment.observe(self.lab.states)
                self.samples.append(sample)
                event = self.detector.observe(sample)
                if event:
                    self.log(event)
                self.check()
                self.record()

    def snapshot(self):
        with self.lock:
            suggestion = advise(self.lab.states, self.status, self.recorder.items, self.lab.auto, self.auto)
            can_compare = "Offline" in self.lab.states.values() and bool(compare(self.lab.states))
            return dict(twin=dict(self.experiment.data or {}), canCompare=can_compare, advice=suggestion, replays=json.loads(json.dumps(self.recorder.items)), replayError=self.recorder.error, forecast=self.forecast.state(), quiz=self.challenge.state(), services=self.lab.states.copy(), mode=self.lab.mode, labAuto=self.lab.auto, ml=self.detector.state(), status=self.status, auto=self.auto, pid=self.process.pid,
                        samples=list(self.samples), events=list(self.events),
                        recoveries=self.recoveries, last=self.last)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data, mime="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.reply(Path(__file__).with_name("dashboard.html").read_bytes(), "text/html")
        elif self.path == "/state":
            state = self.server.monitor.snapshot()
            state["guard"] = self.server.stats.guard.state if self.server.stats else None
            state["containers"] = self.server.stats.latest if self.server.stats else {}
            self.reply(json.dumps(state).encode())
        else:
            self.send_error(404)

    def do_POST(self):
        if (self.headers.get("Origin") != self.server.origin or
                self.headers.get("X-CloudMedic") != "lab"):
            return self.send_error(403)
        if self.server.stats and self.path in {"/watch-"+n for n in (*NAMES,"cancel")}:
            guard = self.server.stats.guard
            name = self.path[7:]
            if name == "cancel":
                guard.stop.set()
            else:
                guard.arm(name)
            return self.reply(b"{}")
        allowed = {"/compare", "/growth", "/stop", "/recover", "/toggle", "/demo", "/reset", "/lab-toggle"}
        allowed.update("/" + op + "-" + n for n in NAMES for op in ("fail", "restore"))
        allowed.update("/quiz-" + op for op in ("new","capture","probe","0","1","2","3","4"))
        if self.path not in allowed:
            return self.send_error(404)
        self.server.monitor.action(self.path[1:])
        self.reply(b"{}")


def main(docker=False, stats=None):
    from sklearn.ensemble import IsolationForest  # Load once before monitoring
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.origin = f"http://127.0.0.1:{server.server_port}"
        server.monitor = Monitor(docker)
        server.stats = stats
        done = threading.Event()
        thread = threading.Thread(target=server.monitor.run, args=(done,), daemon=True)
        thread.start()
        print("CloudMedic is running at", server.origin, flush=True)
        print("Keep this window open. Press Ctrl+C to exit.")
        try:
            if "--no-browser" not in sys.argv:
                webbrowser.open(server.origin)
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            done.set()
            thread.join()
            with server.monitor.lock:
                server.monitor.stop()
                server.monitor.lab.close()
                server.monitor.forecast.close()
                server.monitor.recorder.close()


if __name__ == "__main__":
    mp.freeze_support()
    main()
