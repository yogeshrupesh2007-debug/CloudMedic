"""Start an isolated CloudMedic Compose project and the local dashboard."""
import os
from guard import Guard
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

PROJECT = "cloudmedic-v12"
COMPOSE = ["docker", "compose", "-p", PROJECT, "-f", "compose.yaml"]
SERVICES = ("storage", "orders", "gateway")


def output(*args):
    if args[1] == "stats":
        return subprocess.check_output(args, text=True, timeout=15).strip()
    for seconds in (30, 60):
        try:
            return subprocess.check_output(args, text=True, timeout=seconds).strip()
        except subprocess.TimeoutExpired:
            if seconds == 60:
                raise RuntimeError("No response after two attempts from " + " ".join(args[:3]) +
                                   ". Restart Docker Desktop, then try docker ps in a new terminal.")
            print("Still waiting for Docker. Retrying this read-only check for up to 60 seconds...", flush=True)


def project_ids(service=None):
    args = ["docker", "ps", "--quiet", "--no-trunc", "--filter",
            "label=com.docker.compose.project=" + PROJECT]
    if service is None:
        args.append("--all")
    else:
        args.extend(["--filter", "label=com.docker.compose.service=" + service])
    return output(*args)


def preflight():
    if not shutil.which("docker"):
        raise RuntimeError("Docker CLI missing. Install Docker Desktop, start it, then reopen this launcher.")
    endpoint = output("docker","context","inspect","--format","{{.Endpoints.docker.Host}}")
    if not endpoint.startswith(("npipe://","unix://")) or os.environ.get("DOCKER_HOST"):
        raise RuntimeError("Choose a local Docker Desktop context and clear DOCKER_HOST for this terminal.")
    if output("docker","info","--format","{{.OSType}}") != "linux":
        raise RuntimeError("Choose Linux containers in Docker Desktop.")
    output("docker","compose","version")
    print("Checking existing CloudMedic containers via docker ps...", flush=True)
    if project_ids():
        raise RuntimeError("CloudMedic V12 containers already exist. Close the earlier session or use StopDocker.")
    for port in range(18101,18104):
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1",port))
            except OSError as e:
                raise RuntimeError(f"Port {port} is busy or unavailable. Check other lab sessions.") from e


def parse_stats(raw, ids):
    result = {}
    for row in raw.splitlines():
        fields = row.split("|")
        if len(fields) != 3 or len(fields[0]) < 12:
            continue
        for service, identifier in ids.items():
            if identifier.startswith(fields[0]):
                result[service] = dict(id=identifier[:12],cpu=fields[1],memory=fields[2])
    return result


class ContainerStats:
    def __init__(self, ids):
        self.guard = Guard(PROJECT,ids)
        self.ids = ids
        self.latest = {}
        self.done = threading.Event()
        self.thread = threading.Thread(target=self.poll, daemon=True)

    def poll(self):
        while not self.done.is_set():
            try:
                data = output("docker","stats","--no-stream","--format",
                              "{{.ID}}|{{.CPUPerc}}|{{.MemUsage}}", *self.ids.values())
                self.latest = parse_stats(data, self.ids)
            except (OSError,subprocess.SubprocessError):
                self.latest = {}
            self.done.wait(5)


def run():
    import cloudmedic
    from services import call
    os.chdir(Path(__file__).resolve().parent)
    os.environ["CM_LAB_KEY"] = secrets.token_hex(24)
    print("CloudMedic 12 - checking Docker Desktop, Compose and local ports...", flush=True)
    preflight()
    stats = None
    try:
        print("Starting three services. The first image download may take several minutes.", flush=True)
        subprocess.run(COMPOSE+["up","-d"], check=True)
        ids = {n:project_ids(n) for n in SERVICES}
        if any(len(i)<12 or not i.isalnum() for i in ids.values()) or len(set(ids.values())) != 3:
            raise RuntimeError("Expected three distinct running containers.")
        for _ in range(30):
            if all(call(f"127.0.0.1:{18101+i}") == "Healthy" for i in range(3)):
                break
            time.sleep(1)
        else:
            subprocess.run(COMPOSE+["logs","--tail","12"])
            raise RuntimeError("HTTP services did not become healthy. Check Docker file sharing and logs.")
        print("All three HTTP checks passed.", flush=True)
        for service, identifier in ids.items():
            print(service, identifier[:12], "Healthy", flush=True)
        stats = ContainerStats(ids)
        stats.thread.start()
        cloudmedic.main(docker=True, stats=stats)
    finally:
        if stats:
            stats.guard.close()
            stats.done.set()
        print("Stopping the CloudMedic V12 containers...",flush=True)
        if subprocess.run(COMPOSE+["down"]).returncode:
            print("Cleanup incomplete. Run StopDocker after Docker Desktop is ready.")


if __name__ == "__main__":
    try:
        run()
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print("CloudMedic could not start:",exc)
        print("Check that Docker Desktop is running with Linux containers. Start.bat still runs locally.")
        sys.exit(1)
