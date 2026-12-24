# CloudMedic Studio • Version 12

[![CloudMedic CI](https://github.com/yogeshrupesh2007-debug/CloudMedic/actions/workflows/ci.yml/badge.svg)](https://github.com/yogeshrupesh2007-debug/CloudMedic/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Enabled-2496ED?logo=docker&logoColor=white)
![Machine Learning](https://img.shields.io/badge/ML-Isolation%20Forest-orange?logo=scikitlearn&logoColor=white)
![Database](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-green)

CloudMedic is a local reliability lab. It shows how a single failure spreads through three HTTP services, compares recovery options and checks the predicted outcome against live responses.

## Try the experiment

Run the local or Docker edition below. In **Digital twin**, switch off service recovery and select **Fail storage**. Compare the predicted results, restore Storage and check how many service states matched. Switch recovery back on. Open **Incidents** to replay the failure.

```mermaid
flowchart LR
    Gateway --> Orders --> Storage
```

| Feature | Implementation |
| --- | --- |
| Service monitoring | Python HTTP probes and optional Docker Compose containers |
| Recovery simulator | Dependency rules predict immediate service health |
| Incident replay | SQLite snapshots with CSV summary export |
| Host analytics | Isolation Forest and a 30-second resource forecast |
| Docker recovery | Opt-in, single restart attempt with identity and HTTP checks |

The lab is designed for local experiments. The ML model flags unusual laptop readings. Separate rules control recovery. Keep the dashboard on localhost.

## Quick start on macOS or Linux

With Python 3.12 installed, run these commands from the repository root.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python cloudmedic.py
```

Run the test suite with `.venv/bin/python -m unittest -v`. Docker-specific tests use mocks.

## Windows quick start

Keep your earlier project in its own folder. Press Ctrl+C in its terminal. Extract this full ZIP to a new folder. With Python 3.12 installed, open Start.bat. The first run uses internet to install dependencies in .venv. Keep the terminal open and use the URL it prints if the browser does not open. Ctrl+C stops the lab.

## Run the Docker edition

1. Check the Windows and hardware requirements at https://docs.docker.com/desktop/setup/install/windows-install/ . Use Docker Desktop with Linux containers on your own machine. Start Docker Desktop and wait for the engine. Keep ports 18101, 18102 and 18103 available.
2. Close the previous monitor with Ctrl+C. Run StartDocker.bat from the extracted folder. Start.bat is the original local alternative. Neither needs a cloud provider.
3. Keep the terminal open. The first run downloads the Python packages and python:3.12-slim image. The launcher checks the local context and starts the cloudmedic-v12 project. It requires three container IDs and successful HTTP responses before opening the dashboard.
4. In Overview look for Docker · HTTP health checks. Check that all services are Healthy and the Docker containers table shows three different IDs. Compare them with Docker Desktop or run this in another terminal

    docker ps --filter "label=com.docker.compose.project=cloudmedic-v12"

5. Follow the three-minute demo below. A simulated 503 is an application failure. The container continues running. The timer clears the injected error. Outside an armed test, stopped containers require a manual start.
6. Press Ctrl+C in the original terminal to stop. If cleanup is interrupted, use StopDocker.bat with the same local Docker Desktop context to remove the lab containers and network. The databases and image remain.

The dashboard, ML model, worker and databases run on Windows. Only Gateway, Orders and Storage run inside Linux containers. These are small HTTP simulations. Docker metrics refresh separately and can lag. Laptop charts show host data. Pending or unavailable means that Docker stats has not returned a reading. The app does not install Docker, change WSL settings or deploy to a public cloud.

If startup fails, check the terminal message. For missing Docker, reopen after installation. For an existing lab, close your earlier session before using StopDocker. For mount errors, check that Docker Desktop can read the extracted folder and services.py. For image download errors check connectivity. Start.bat allows continued testing without Docker.

## Version 12 • One-shot container recovery

Exit V10 using Ctrl+C in its terminal. Wait for the earlier project to leave Docker Desktop before opening StartDocker.bat here. Use Linux containers. The dashboard runs locally. No Docker daemon socket is passed to containers.

1. With three healthy services, go to Overview and find Container recovery test. Choose Storage and click Arm recovery. Wait for Armed. This watch runs for 90 seconds independently of the HTTP recovery toggle.
2. In Docker Desktop expand cloudmedic-v12. Compare the Storage ID with the ID shown in the watch. Stop only that Storage container using its square Stop control. Leave the group running. Never use Delete for this test.
3. The watcher checks the original ID and Compose project and service labels. It looks for two exited readings separated by two seconds. It requests one start and waits for Docker running plus all three HTTP checks. The monitor never sends a stop command for this test. Do not stop unrelated services or exit CloudMedic during the test.
4. Look for Recovered. restart_trials.csv in this folder records each trial. ElapsedSeconds starts at the first confirmed observation of an exited state and ends when the watcher finishes. It excludes the time Docker took to stop. Only Recovered rows represent verified successes. Compare these with each other separately from application faults and worker crashes.
5. For Blocked, Expired, Skipped or Unverified check Docker Desktop. If the Storage container is still stopped, click its individual Start control. Cancel watch disarms a pending test. A start already submitted to Docker cannot be cancelled here. Each test needs fresh arming. Ctrl+C closes the whole project as usual.

The model matches an observed exit, including an intentional stop during the armed window. It cannot infer why a container exited or recreate deleted containers. Keep the local dashboard private. The CSV contains container IDs. Exclude it from public submissions.

## Verification

Run the automated tests as described below. Launcher tests use mock Docker responses. A real Docker test requires the three running containers and the HTTP exercise above.

## Using the dashboard

- Overview shows your three linked HTTP checks and a separate worker. Hover over CPU and memory charts for individual samples. Switch themes in the header.
- Digital twin shares the live service controls with Overview. Switching tabs keeps the same experiment running.
- Incidents includes a filter, replay slider, session events and CSV export of all retained incident summaries. The filter affects the table only. Duration runs from the first failed check to the recorded recovery.
- Analytics shows the 30-second forecast, error comparison and anomaly detector. Lower error is better. Each resource has its own chart scale.
- Diagnosis lab lets you practice with one missing reading.

To reuse history, stop V10 first. Before launching V12, copy incidents.sqlite3 and history.sqlite3 from the old folder into the new folder if desired. Leave the originals untouched. Windows may hide extensions. The two databases store local incident snapshots and laptop readings. The model and forecast comparison restart with every launch.

## Three-minute demo

On Digital twin turn service recovery off, fail Storage and compare options. Explain why restoring Gateway cannot repair the broken dependency. Restore Storage and check the match count. Re-enable service recovery. Open Incidents, review the middle frame of the last incident and export the summary. Show the difference between the recorded state and current live checks on Overview.

## Compare before restoring

1. Wait for three healthy HTTP checks. Switch Service recovery off, then click Fail storage.
2. Click Compare options. The frozen table compares no action and clearing each service's own fault. All three live cards should stay unchanged.
3. Pick the row with the most healthy services. Use Restore storage on the live card. Check whether the blue row matches the predicted states. Turn service recovery back on.

Try a harder case. With service recovery off, fail Gateway first and then Storage. Compare options. Clearing Storage should leave Gateway offline because it has its own failure. Restore storage, compare again and restore Gateway. Re-enable automatic recovery.

The model in twin.py uses the dependency order Storage, Orders, Gateway. A direct fault returns Offline. A caller with a failing dependency returns Degraded. Other services return Healthy. A simulated restore removes only the target's direct fault. Real Restore controls are enabled only for direct faults. The simulation models immediate states only. It does not forecast timing, retries, infrastructure damage or production failures. The separate demo worker is outside this model. Missing or inconsistent readings disable comparison. An unrelated state change expires the snapshot. Results last until the next comparison or exit.

## Recovery advisor experiment

Optional before first launch only: with Version 10 stopped, copy its incidents.sqlite3 into this new folder if there is no database there yet. Keep the original. Windows may hide the extension. This brings over your Version 6 replays. Otherwise start fresh.

1. Leave Service recovery on. Wait for all services to show Healthy. Click Fail storage. Read the advice as the lab recovers automatically in about ten seconds.
2. Once healthy, turn Service recovery off. Click Fail storage again. Compare the current advice with the earlier advice. Look for the number of matching recoveries and median time.
3. Click Restore storage. Verify the live checks return to Healthy and turn Service recovery back on. Use Incident replay to inspect the recorded states.

advisor.py matches service and worker states against four known single-fault patterns. It uses only completed, untruncated incidents with exactly one matching unhealthy frame. For automatic recovery, the suggested time to inspect the log is the longer of the normal timer or rounded historical median, plus three seconds. This is a lab heuristic. Manual delays can affect the median. An old recovery is not proof of which action fixed it. The advisor has no control over the existing recovery timers. Check the live states when several faults overlap.

## First replay

Wait for all three live services to show Healthy. Leave Service recovery on. Click Fail storage once. After about 10 seconds the live services should recover. Press Play replay. Drag the slider to the middle. Compare the past service states with the live cards below. The two views can disagree because they describe different moments. Close the terminal with Ctrl+C and run Start again to check that the incident is still available.

replay.py stores the 30 latest incidents in incidents.sqlite3. It captures state changes, including the last healthy snapshot when available and the latest host readings at each change. Overlapping failures belong to the same incident until everything recovers. Playback steps take 1.5 seconds each regardless of the time between checks. The timestamp shows actual observation time. If more than 100 frames occur in one incident, the first and most recent 99 remain. Replay never executes a recorded action. Keep both local databases out of public repositories. Version 5 did not record these service states, so the replay archive starts empty.

## First forecast experiment

Wait for 30 laptop samples. CPU and memory cards each show the current value and a projection 30 seconds ahead. A warning appears at 90% or if the chosen projection reaches 90% in this window. The 90% threshold is a teaching choice. Warnings do not trigger restarts. A short trend cannot establish that a crash is coming.

Click Simulate memory growth. The example rises by 0.7 percentage points per second from 55% to 75.3% in 29 seconds. At that rate another 14.7 points takes 21 seconds. Projected usage in 30 seconds is 96.3%. Only the separate simulation text changes. Host readings, the database and the anomaly model are unaffected.

## How to evaluate the forecast

forecast.py fits a straight line by least squares using actual elapsed seconds across 30 recent samples. It projects the line 30 seconds ahead, limiting output to 0–100%. A gap over five seconds clears the rolling window and outstanding predictions.

After about one minute, each due forecast is compared against the first real reading at or up to two seconds after its target. For CPU and memory separately, compare mean absolute error (MAE) with using the last observed value as the prediction. A forecast of 65% followed by 68% is off by 3 percentage points. Lower MAE wins. The first 10 scored outcomes are needed before switching away from the last reading. Then the method with the lower recent error is selected for each resource separately (ties favor the last reading). Each choice is fixed before its outcome arrives. The dashboard shows chosen error, trend error and unchanged error. Selection can lag changes in workload and is not guaranteed to beat either method. This rolling comparison covers the latest 100 matched pairs in this run. Give it several minutes and record when a simple unchanged guess wins. CPU usage often varies too fast for a straight line.

## Local data

The app creates history.sqlite3 in this folder. It retains up to 10,000 live samples across restarts, with UTC time, CPU and memory percentages and projections. The forecast window and error scores restart each session. Close CloudMedic before deleting the database if you want to clear it. Do not include this file or .venv when sharing the project. No cloud account is required.

## Diagnosis challenge

The first card is a simulated practice case independent of the live services. Choose one answer, then reveal the missing check. Next case cycles through six examples. Each submitted answer counts once. Session scores reset on exit.

The lab assumes a fixed dependency chain and zero or one direct failure. diagnosis.py generates the expected HTTP codes for each explanation and discards explanations that disagree with any visible check. If several remain, it chooses a missing check that minimizes the largest remaining set of explanations. This is deterministic reasoning. The separate Isolation Forest only scores laptop metrics.

For a live case, click Fail storage, then Capture live case before recovery. This freezes a copy of the latest service statuses converted to 200 or 503, hiding Storage. The live cards continue updating. Repeat with Fail orders. Compare the snapshots before and after revealing Storage. The capture rejects known multiple direct failures or unreachable services. Lab probes are sequential, so capture again if a transition produces inconsistent readings.

## Two experiments

1. Wait for all three services to be Healthy. Click Fail storage. Storage deliberately returns HTTP 503. Orders can answer its own health request but its Storage check fails, so it reports Degraded. Gateway in turn reports Degraded. The monitor clears the injected fault after about ten seconds. See the incident list. The worker recovery counter only tracks the separate demo process.
2. Click Service recovery to switch it off. Click Fail orders. Predict which service stays healthy before looking. Click Restore orders, then re-enable service recovery. Compare the two incidents. A useful demo explains why restarting Gateway would not fix either failure.

Local mode runs three real HTTP listeners in separate threads in one Python process. They model a dependency chain with health requests only. They do not process real orders or store data. Unreachable means a probe failed, which is different from an injected HTTP 503. An HTTP timeout alone never triggers a Docker start.

## Machine learning

The original demo worker still runs separately. Simulate crash stops that worker only. Its automatic restart is triggered by a missed heartbeat. The service controls are independent of this worker.

detector.py learns from 60 pairs of host CPU and RAM readings. Isolation Forest builds random trees by splitting the data on randomly chosen features and thresholds. Points that are isolated in fewer splits on average are more unusual. A negative decision margin means the sample falls below the model cutoff. It is not a probability or a crash prediction. A minute is a short teaching baseline. Try Relearn baseline during a different workload. Test synthetic spike scores (99, 98) separately. Neither score controls recovery.

## Source and tests

- services.py implements the HTTP health probes, simulated failures and recovery timer.
- cloudmedic.py runs the local dashboard API, worker and monitor.
- dashboard.html draws the charts and service cards.
- detector.py trains and scores the model.

Run tests in PowerShell after setup with

    .\.venv\Scripts\python.exe -m unittest -v

Keep the monitor on your own machine. It has no user login. Session history clears on exit.
