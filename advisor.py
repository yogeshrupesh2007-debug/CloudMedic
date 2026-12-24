"""Read-only suggestions for the four known single-fault lab patterns."""
from datetime import datetime
from statistics import median

ORDER = ("storage", "orders", "gateway", "worker")
PATTERNS = {
    ("Offline", "Degraded", "Degraded", "Healthy"): "storage",
    ("Healthy", "Offline", "Degraded", "Healthy"): "orders",
    ("Healthy", "Healthy", "Offline", "Healthy"): "gateway",
    ("Healthy", "Healthy", "Healthy", "Offline"): "worker",
}
REASONS = {
    "storage": "Orders needs Storage, and Gateway needs Orders. Both callers are still responding.",
    "orders": "Storage is healthy. Gateway depends on Orders and inherits its error.",
    "gateway": "Both downstream services are healthy. Gateway alone reports a direct error.",
    "worker": "The worker missed its heartbeat. All three HTTP services are healthy.",
}


def evidence(states, items):
    times = []
    for item in items:
        if item["status"] != "Recovered" or item.get("truncated"):
            continue
        frames = item["frames"]
        faults = [f for f in frames if any(s != "Healthy" for s in f["states"].values())]
        if len(faults) != 1 or faults[0]["states"] != states:
            continue
        elapsed = datetime.fromisoformat(frames[-1]["time"]) - datetime.fromisoformat(faults[0]["time"])
        if elapsed.total_seconds() >= 0:
            times.append(elapsed.total_seconds())
    return times


def advise(services, worker, items, service_auto, worker_auto):
    states = dict(services, worker=worker)
    key = tuple(states.get(n) for n in ORDER)
    if worker == "Starting":
        return dict(title="Checking worker", reason="Waiting for the first heartbeat.", action="", history="")
    if key == ("Healthy",)*4:
        return dict(title="All checks passed", reason="The three services and the demo worker are responding.",
                    action="To try a failure, turn service recovery off and select Fail storage.", history="")
    root = PATTERNS.get(key)
    if not root:
        return dict(title="More evidence needed", reason="The readings do not match one isolated lab fault.",
                    action="Check unreachable services and the event log. Recheck each direct failure separately.", history="")
    durations = evidence(states, items)
    auto = worker_auto if root == "worker" else service_auto
    button = "Restart now" if root == "worker" else "Restore " + root
    delay = 5 if root == "worker" else 10
    history = "No matching completed incident yet. Using the lab dependency rules."
    if durations:
        typical = median(durations)
        history = f"Matching recoveries: {len(durations)} · Median time: {typical:.1f} s · Most recent: {durations[0]:.1f} s"
    if auto:
        action = f"Allow automatic recovery (about {delay} seconds from detection)."
        if durations:
            action += f" If still offline after {max(delay+3,round(typical)+3)} seconds, inspect the event log."
    else:
        action = f"Select {button}."
    action += " Verify that all four checks return to Healthy."
    return dict(title=root.title()+" is offline",reason=REASONS[root],action=action,history=history)
