"""Short-horizon trend projection and forward-only evaluation."""
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import time

WINDOW = HORIZON = 30
LIMIT = 90


def trend(rows, column):
    """Fit a least-squares line using elapsed seconds relative to now."""
    xs = [r[0] - rows[-1][0] for r in rows]
    ys = [r[column] for r in rows]
    mx, my = sum(xs)/len(xs), sum(ys)/len(ys)
    slope = sum((x-mx)*(y-my) for x,y in zip(xs,ys)) / sum((x-mx)**2 for x in xs)
    intercept = my - slope*mx
    estimate = min(100, max(0, intercept + HORIZON*slope))
    warning = "No crossing projected"
    if ys[-1] >= LIMIT:
        warning = "Already at or above 90%"
    elif estimate >= LIMIT and slope > 0 and intercept < LIMIT:
        warning = f"90% in about {max(1,round((LIMIT-intercept)/slope))} s"
    elif estimate >= LIMIT:
        warning = "Projected above 90% · check latest reading"
    return dict(current=ys[-1], estimate=round(estimate, 2), warning=warning,
                alert=ys[-1] >= LIMIT or estimate >= LIMIT)


class Forecast:
    def __init__(self, path=None):
        self.path = path or Path(__file__).with_name("history.sqlite3")
        self.rows = deque(maxlen=WINDOW)
        self.pending = deque()
        self.errors = deque(maxlen=100)
        self.live = []
        self.demo = None
        self.saved = 0
        self.db = None
        self.error = False

    def simulate(self):
        # No call to observe: simulated values never enter live metrics.
        self.demo = trend([(i, 55+i*0.7) for i in range(WINDOW)], 1)

    def observe(self, sample, now=None):
        t = time.monotonic() if now is None else now
        if self.rows and t-self.rows[-1][0] > 5:
            self.rows.clear()
            self.pending.clear()
            self.live = []
        self.rows.append((t, *sample))
        while self.pending and self.pending[0][0] <= t:
            due, forecasts = self.pending.popleft()
            if t-due <= 2:
                self.errors.append([abs(f["trend"]-y) for f,y in zip(forecasts,sample)]
                                   + [abs(f["current"]-y) for f,y in zip(forecasts,sample)]
                                   + [abs(f["estimate"]-y) for f,y in zip(forecasts,sample)])
        if len(self.rows) == WINDOW:
            self.live = [trend(self.rows, i) for i in (1,2)]
            # Freeze each choice at issue time. Future errors score that exact choice.
            for i, forecast in enumerate(self.live):
                forecast["trend"] = forecast["estimate"]
                use_trend = len(self.errors) >= 10 and sum(e[i] for e in self.errors) < sum(e[i+2] for e in self.errors)
                forecast["method"] = "Trend" if use_trend else "Last reading"
                if not use_trend:
                    forecast["estimate"] = forecast["current"]
                    forecast["alert"] = forecast["current"] >= LIMIT
                    forecast["warning"] = "Already at or above 90%" if forecast["alert"] else "No crossing projected"
            self.pending.append((t+HORIZON, self.live))
        if not self.error:
            try:
                self.write(sample)
            except sqlite3.Error:
                self.error = True

    def write(self, sample):
        if self.db is None:
            self.db = sqlite3.connect(self.path, timeout=0.3, check_same_thread=False)
            self.db.execute("""CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY, utc TEXT, cpu REAL, memory REAL,
                cpu_30s REAL, memory_30s REAL)""")
            self.saved = self.db.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
        values = [f["estimate"] for f in self.live] or [None,None]
        with self.db:
            self.db.execute("INSERT INTO readings VALUES(NULL,?,?,?,?,?)",
                            (datetime.now(timezone.utc).isoformat(), *sample, *values))
            if self.saved >= 10000:
                self.db.execute("DELETE FROM readings WHERE id=(SELECT MIN(id) FROM readings)")
        self.saved = min(10000, self.saved+1)

    def state(self):
        averages = [round(sum(c)/len(c),2) for c in zip(*self.errors)]
        return dict(count=len(self.rows), live=self.live, demo=self.demo, saved=self.saved,
                    error=self.error, mae=averages, evaluated=len(self.errors))

    def close(self):
        if self.db is not None:
            self.db.close()
