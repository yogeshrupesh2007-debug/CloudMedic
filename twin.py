"""Read-only model for the three HTTP checks. No service control imports."""
CHAIN = ("storage", "orders", "gateway")


def project(failed):
    predicted = {}
    blocked = False
    for name in CHAIN:
        if name in failed:
            state = "Offline"
        elif blocked:
            state = "Degraded"
        else:
            state = "Healthy"
        predicted[name] = state
        blocked = state != "Healthy"
    return predicted


def compare(states):
    failed = {n for n in CHAIN if states.get(n) == "Offline"}
    if project(failed) != states:
        return []
    plans = []
    for target in (None, *reversed(CHAIN)):
        after = project(failed - {target})
        plans.append(dict(target=target, after=after, healthy=list(after.values()).count("Healthy")))
    return plans


class Experiment:
    def __init__(self):
        self.data = None

    def freeze(self, states):
        rows = compare(states)
        if rows and "Offline" in states.values():
            self.data = dict(before=states.copy(), plans=rows, status="Ready")

    def observe(self, states, command=""):
        d = self.data
        if not d or d["status"] != "Ready":
            return
        if command.startswith("restore-"):
            target = command.split("-")[1]
            if d["before"].get(target) == "Offline":
                plan = next(p for p in d["plans"] if p["target"] == target)
                d["target"] = target
                d["actual"] = states.copy()
                d["matches"] = sum(states.get(n) == plan["after"][n] for n in CHAIN)
                d["status"] = "Checked"
                return
        if states != d["before"]:
            d["status"] = "Expired"
