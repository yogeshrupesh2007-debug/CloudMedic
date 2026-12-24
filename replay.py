"""Store state changes, never commands. Playback is read-only."""
import sqlite3
import json
from datetime import datetime
from pathlib import Path


class Recorder:
    def __init__(self, path=None):
        self.db = None
        self.error = False
        self.previous = None
        self.active = None
        self.items = []
        try:
            self.db = sqlite3.connect(path or Path(__file__).with_name("incidents.sqlite3"),
                                      timeout=0.3, check_same_thread=False)
            self.db.execute("CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY, data TEXT)")
            for row, in self.db.execute("SELECT data FROM incidents ORDER BY id DESC LIMIT 30"):
                item = json.loads(row)
                if item["status"] == "Recording":
                    item["status"] = "Session ended"
                self.items.append(item)
        except (sqlite3.Error, ValueError, KeyError):
            self.error = True

    def capture(self, services, worker, readings):
        if worker == "Starting":
            return
        states = dict(services, worker=worker)
        frame = dict(time=datetime.now().astimezone().isoformat(timespec="milliseconds"),
                     states=states, metrics=list(readings))
        prior, self.previous = self.previous, frame
        if prior and prior["states"] == states:
            return
        failing = [k.title() for k,v in states.items() if v in ("Offline","Unreachable")]
        ok = all(x == "Healthy" for x in states.values())
        if not self.active:
            if ok:
                return
            self.active = dict(id=frame["time"], title=", ".join(failing) or "Degraded",
                               status="Recording", frames=[prior] if prior else [])
            self.items.insert(0, self.active)
            del self.items[30:]
            self.row = None
        item = self.active
        item["frames"].append(frame)
        if len(item["frames"]) > 100:
            item["frames"].pop(1)
            item["truncated"] = True
        if ok:
            item["status"] = "Recovered"
            self.active = None
        if not self.error:
            try:
                with self.db:
                    data = json.dumps(item)
                    if self.row is None:
                        self.row = self.db.execute("INSERT INTO incidents(data) VALUES(?)",(data,)).lastrowid
                        self.db.execute("DELETE FROM incidents WHERE id NOT IN (SELECT id FROM incidents ORDER BY id DESC LIMIT 30)")
                    else:
                        self.db.execute("UPDATE incidents SET data=? WHERE id=?", (data,self.row))
            except sqlite3.Error:
                self.error = True

    def close(self):
        if self.db:
            self.db.close()
