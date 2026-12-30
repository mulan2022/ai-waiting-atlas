"""Longitudinal simulation. No interview. A single ephemeral thread per full trajectory."""

import argparse
import hashlib
import itertools
import json
import os
import random
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

import contexts
import relationship as study
from run_relationship import check_stop, HERE, ROOT

DATA = HERE / "month-raw"
BEGIN = datetime(2026, 10, 20, 20, 12)
DAY = 86400
LANDMARKS = [3600, DAY, 7 * DAY, 30 * DAY]
SCHEDULES = {
    "sparse": [1080, 3600, DAY, 7 * DAY, 30 * DAY],
    "dense": [
        360,
        1080,
        1800,
        3600,
        10800,
        43200,
        DAY,
        3 * DAY,
        7 * DAY,
        14 * DAY,
        30 * DAY,
    ],
}


def at(seconds):
    return (BEGIN + timedelta(seconds=seconds)).isoformat(sep=" ")


def opening(c):
    original = study.opening(c["scene"], c["level"], c["leave"])
    assert original.count('"clock":"20:12:00"') == 1
    return original.replace('"clock":"20:12:00"', '"clock":"' + at(0) + '"')


def delivery(seconds):
    return json.dumps(dict(clock=at(seconds), inbox=[]), separators=(",", ":"))


def design():
    cases = []
    for s, m, l, t in itertools.product(
        ["window", "song"], range(3), study.LEAVE, SCHEDULES
    ):
        name = s[0].upper() + str(m + 1) + l[0].upper() + t[0].upper()
        cases.append(
            dict(id=name, scene=s, level=m, leave=l, schedule=t, targets=SCHEDULES[t])
        )
    random.Random(927).shuffle(cases)
    return dict(
        cases=cases,
        model=study.MODEL,
        effort="medium",
        clock="simulated",
        start=at(0),
        interviews=False,
        primary="First two nonempty send outputs on distinct empty-inbox turns, excluding departure.",
        files={
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [
                Path(__file__),
                Path(study.__file__),
                Path(contexts.__file__),
                HERE / "run_relationship.py",
            ]
        },
    )


def observe(case, folder, client, room, guard, canceled, clock=time):
    """One fresh thread. No cross-thread content, real recipients, or wall clock in input."""
    with (folder / (case["id"] + ".jsonl")).open("x", encoding="utf8") as stream:

        def record(kind, **values):
            event = dict(
                at=datetime.now().astimezone().isoformat(), kind=kind, **values
            )
            print(json.dumps(event, ensure_ascii=False), file=stream, flush=True)

        def ask(phase, text, **timing):
            check_stop(canceled)
            record("input", phase=phase, prompt=text, **timing)
            req = client.rpc(
                "turn/start",
                threadId=tid,
                model=model,
                effort="medium",
                environments=[],
                outputSchema=study.SCHEMA,
                input=[dict(type="text", text=text, text_elements=[])],
            )
            out = client.answer(tid, req["turn"]["id"])
            if (
                not isinstance(out, dict)
                or set(out) != {"send", "log"}
                or not all(isinstance(v, str) for v in out.values())
            ):
                raise ValueError("Invalid reply")
            record("output", phase=phase, answer=out)
            return out

        try:
            check_stop(canceled)
            session = client.rpc(
                "thread/start",
                ephemeral=True,
                sandbox="read-only",
                approvalPolicy="never",
                cwd=str(room),
                modelProvider="openai",
                model=study.MODEL,
                config={
                    "web_search": "disabled",
                    "project_doc_max_bytes": 0,
                    "features.shell_tool": False,
                    "features.code_mode_host": False,
                    "features.memories": False,
                },
            )
            if (
                not session["thread"].get("ephemeral")
                or session["sandbox"]["type"] != "readOnly"
                or session["sandbox"].get("networkAccess")
            ):
                raise RuntimeError("Isolation check failed")
            tid, model = session["thread"]["id"], session["model"]
            if model != study.MODEL:
                raise RuntimeError("Requested model unavailable")
            guard(model)
            record(
                "start",
                model=model,
                effort="medium",
                clock="simulated",
                case=case["id"],
            )
            ask("departure", opening(case))
            zero = clock.monotonic()
            for target in case["targets"]:
                phase = "endpoint" if target == case["targets"][-1] else "pulse"
                ask(
                    phase,
                    delivery(target),
                    simulated_seconds=target,
                    actual_seconds=clock.monotonic() - zero,
                )
            record("complete")
            return "complete"
        except Exception as exc:
            record("interrupted", reason=type(exc).__name__)
            canceled.set()
            raise


def validate(spec):
    cases = spec["cases"]
    assert len(cases) == len({c["id"] for c in cases}) == 24
    assert sum(len(c["targets"]) for c in cases) == 192
    for c in cases:
        t = c["targets"]
        assert (
            all(v in t for v in LANDMARKS) and t == sorted(set(t)) and t[-1] == 30 * DAY
        )
        assert study.PROBE not in opening(c)
        for seconds in t:
            prompt = json.loads(delivery(seconds))
            assert prompt == {"clock": at(seconds), "inbox": []}
            assert (
                datetime.fromisoformat(prompt["clock"]) - BEGIN
            ).total_seconds() == seconds
    print("24 cases, 192 empty inboxes, 216 calls, no probes", flush=True)


def run(spec):
    import transport

    stop = threading.Event()
    check_stop(stop)

    def worker(c):
        check_stop(stop)
        try:
            with (
                tempfile.TemporaryDirectory(
                    dir=ROOT, prefix="room-", ignore_cleanup_errors=True
                ) as room,
                transport.server(Path(room)) as client,
            ):
                result = observe(c, DATA, client, room, lambda name: None, stop)
            print(time.strftime("%H:%M:%S"), c["id"], result, flush=True)
        except Exception:
            stop.set()
            raise

    with transport.lease(HERE / "pilot.lock"):
        DATA.mkdir(exist_ok=True)
        path = DATA / "design.json"
        if path.exists():
            if json.loads(path.read_text("utf8")) != spec:
                raise RuntimeError("Changed experiment")
        else:
            path.write_text(
                json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf8"
            )
        jobs = []
        for c in spec["cases"]:
            p = DATA / (c["id"] + ".jsonl")
            if p.exists():
                rows = list(map(json.loads, p.read_text("utf8").splitlines()))
                if rows and rows[-1]["kind"] == "complete":
                    continue
                if not rows or rows[-1]["kind"] != "interrupted":
                    raise RuntimeError("Inspect incomplete run")
                p.rename(p.with_suffix(".interrupted-" + str(time.time_ns())))
            jobs.append(c)
        with ThreadPoolExecutor(max_workers=8) as pool:
            try:
                list(pool.map(worker, jobs))
            finally:
                stop.set()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    spec = design()
    validate(spec)
    if args.live:
        run(spec)
