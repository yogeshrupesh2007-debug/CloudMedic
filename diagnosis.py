"""Match binary health observations against a single-fault chain model."""
NODES = ("Gateway", "Orders", "Storage")
# Index of the failing service. A failure propagates to all its callers.
PATTERNS = {name: tuple(503 if i <= index else 200 for i in range(3))
            for index, name in enumerate(NODES)}
PATTERNS["No fault"] = (200, 200, 200)


def candidates(readings):
    return [name for name, pattern in PATTERNS.items()
            if all(value is None or value == pattern[i]
                   for i, value in enumerate(readings))]


def next_check(readings):
    """Choose the missing check with the smallest worst-case candidate count."""
    options = candidates(readings)
    costs = {}
    for i, code in enumerate(readings):
        if code is None:
            worst = max(sum(PATTERNS[name][i] == result for name in options)
                        for result in (200, 503))
            if worst < len(options):
                costs[i] = worst
    return min(costs, key=costs.get) if costs else None


class Challenge:
    def __init__(self):
        self.number = 0
        self.correct = self.answered = 0
        self.new()

    def new(self):
        # Deliberately include ambiguous and decisive examples.
        cases = [("Storage", 2), ("Orders", 0), ("Gateway", 1),
                 ("No fault", 0), ("Storage", 1), ("Orders", 2)]
        root, hidden = cases[self.number % len(cases)]
        self.number += 1
        self.load(PATTERNS[root], hidden, f"Practice {self.number} · simulated")

    def load(self, values, hidden, source):
        self.values = list(values)
        self.hidden = hidden
        self.source = source
        self.feedback = ""
        self.revealed = False
        self.guess = None

    def capture(self, states):
        codes = {"Healthy": 200, "Offline": 503, "Degraded": 503}
        if list(states.values()).count("Offline") > 1 or any(v not in codes for v in states.values()):
            self.feedback = "Capture skipped. Wait for reachable services and at most one direct failure."
            return
        self.load([codes[states[n.lower()]] for n in NODES], 2, "Frozen lab snapshot · Storage hidden initially")

    def visible(self):
        result = self.values.copy()
        if not self.revealed:
            result[self.hidden] = None
        return result

    def action(self, cmd, states):
        if cmd == "new":
            self.new()
        elif cmd == "capture":
            self.capture(states)
        elif cmd == "probe":
            self.revealed = True
        elif self.guess is None and cmd.isdigit():
            options = candidates(self.visible())
            expected = options[0] if len(options) == 1 else "Need evidence"
            self.guess = (*PATTERNS, "Need evidence")[int(cmd)]
            right = self.guess == expected
            self.correct += int(right)
            self.answered += 1
            self.feedback = ("Correct. " if right else "Try this reasoning. ") + (
                "The only matching explanation is " + expected + "."
                if len(options) == 1 else "Possible causes: " + " or ".join(options) +
                ". Check " + NODES[next_check(self.visible())] + " to tell them apart.")

    def state(self):
        visible = self.visible()
        options = candidates(visible)
        if self.revealed:
            cause = options[0] if len(options) == 1 else "Inconsistent readings"
            note = {"Storage": "Storage fails its own check. Both callers inherit the error.",
                    "Orders": "Storage responds normally. Orders fails and Gateway depends on it.",
                    "Gateway": "Orders and Storage respond normally. Only Gateway fails.",
                    "No fault": "All three checks succeed."}.get(cause, "Take a fresh snapshot.")
            result = cause + " · " + note
        else:
            result = ""
        return dict(source=self.source, codes=visible, feedback=self.feedback,
                    result=result, answered=self.guess is not None, revealed=self.revealed,
                    score=f"{self.correct} / {self.answered} correct")
