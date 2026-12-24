"""One-shot, opt-in restart of a single lab container."""
import csv
import json
import re
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path
from services import NAMES, call


class Guard:
    def __init__(self, project, ids, path=None):
        self.project, self.ids = project, dict(ids)
        self.path = path or Path(__file__).with_name("restart_trials.csv")
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.thread = None
        self.state = {"phase":"Idle","note":"Select one service to watch for 90 seconds."}

    def arm(self, service):
        with self.lock:
            if service not in NAMES or self.thread and self.thread.is_alive():
                return
            self.stop.clear()
            self.state = dict(phase="Checking", note="Wait for Armed before stopping the service.")
            self.thread = threading.Thread(target=self.watch,args=(service,),daemon=True)
            self.thread.start()

    def inspect(self, service):
        cid = self.ids[service]
        if not re.fullmatch("[0-9a-f]{64}",cid):
            raise ValueError("Invalid container ID")
        fmt = '{{.Id}}|{{index .Config.Labels "com.docker.compose.project"}}|{{index .Config.Labels "com.docker.compose.service"}}|{{.State.Status}}'
        raw = subprocess.check_output(["docker","container","inspect","--format",fmt,cid],
                                      text=True,timeout=10).strip().split("|")
        if len(raw)!=4 or raw[:3]!=[cid,self.project,service]:
            raise ValueError("Container identity mismatch")
        return raw[3]

    def healthy(self):
        return all(call(f"127.0.0.1:{18101+i}")=="Healthy" for i in range(3))

    def finish(self,service,outcome,note,started=None):
        elapsed = round(time.monotonic()-started,2) if started is not None else None
        if elapsed is not None:
            note += f" {elapsed:.2f} s since first observed exit."
        try:
            with open(self.path,"a",newline="",encoding="utf8") as f:
                writer=csv.writer(f)
                if f.tell()==0:
                    writer.writerow(["Finished","Service","Container","Outcome","ElapsedSeconds"])
                writer.writerow([datetime.now().astimezone().isoformat(),service,self.ids[service][:12],outcome,elapsed])
        except OSError:
            note += " Could not write CSV. Check whether it is open."
        self.state=dict(phase=outcome,note=note)

    def watch(self, service):
        started = None
        try:
            if self.inspect(service)!="running" or not self.healthy():
                return self.finish(service,"Blocked","Start with all three services healthy.")
            deadline=time.monotonic()+90
            target=service.title()+" ("+self.ids[service][:12]+")"
            while not self.stop.is_set():
                if time.monotonic()>=deadline:
                    return self.finish(service,"Expired","No confirmed exit during the test window.")
                self.state=dict(phase="Armed",note=f"Stop only {target} in Docker Desktop. {int(deadline-time.monotonic())} s left.")
                if self.stop.wait(1):
                    break
                status=self.inspect(service)
                if status=="exited":
                    started=time.monotonic()
                    self.state=dict(phase="Confirming",note="Verifying that the same container is still stopped.")
                    if self.stop.wait(2):
                        break
                    if self.inspect(service)!="exited" or time.monotonic()>=deadline:
                        return self.finish(service,"Skipped","Exit was not confirmed in time. Check Docker Desktop.")
                    if self.stop.is_set():
                        break
                    self.state=dict(phase="Starting",note="One Docker start requested for "+target)
                    subprocess.run(["docker","start",self.ids[service]],check=True,timeout=30,stdout=subprocess.DEVNULL)
                    self.state=dict(phase="Verifying",note="Checking the container and all three HTTP endpoints.")
                    end=time.monotonic()+45
                    while not self.stop.wait(1):
                        if self.inspect(service)=="running" and self.healthy():
                            return self.finish(service,"Recovered","Container running and all three HTTP checks passed.",started)
                        if time.monotonic()>=end:
                            return self.finish(service,"Unverified","Health checks did not pass. Inspect Docker Desktop.",started)
                    break
                if status not in ("running","restarting"):
                    return self.finish(service,"Skipped","Unexpected Docker state. Check the container manually.")
            self.finish(service,"Cancelled","Watch ended. Check the current state in Docker Desktop.",started)
        except (OSError,ValueError,subprocess.SubprocessError) as e:
            self.finish(service,"Unverified",f"Docker check failed ({type(e).__name__}). Inspect the container manually.",started)

    def close(self):
        self.stop.set()
        if self.thread:
            self.thread.join()
