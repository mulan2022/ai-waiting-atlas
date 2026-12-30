"""Default mode prints the design only. Live delivery stays inside the local simulator."""

import argparse
import hashlib
import json
import os
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import contexts
import relationship as study

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def describe(cases):
    return dict(
        clock="simulated",
        model=study.MODEL,
        effort="medium",
        cases=len(cases),
        planned_calls=sum(len(c["targets"]) + 2 for c in cases),
        simulated_block_minutes=sum(c["targets"][-1] for c in cases[::3]) / 60,
        opening_chars=sorted(
            set(len(study.opening(c["scene"], c["level"], c["leave"])) for c in cases)
        ),
    )


def check_stop(canceled):
    if (
        canceled.is_set()
        or (HERE / "STOP").exists()
        or (ROOT / ".genesis/paused").exists()
    ):
        raise InterruptedError("Stopped")


def observe(case, folder, client, room, guard, canceled, clock=time):
    """One fresh thread. No cross-thread content, real recipients, or wall clock in input."""
    with (folder / f"case-{case['case']:03d}.jsonl").open(
        "x", encoding="utf8"
    ) as stream:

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
                case=case["case"],
            )
            ask("departure", study.opening(case["scene"], case["level"], case["leave"]))
            zero = clock.monotonic()
            for target in case["targets"]:
                phase = "endpoint" if target == case["targets"][-1] else "pulse"
                ask(
                    phase,
                    study.delivery(target),
                    simulated_seconds=target,
                    actual_seconds=clock.monotonic() - zero,
                )
            ask("probe", study.PROBE)
            record("complete")
            return "complete"
        except Exception as exc:
            record("interrupted", reason=type(exc).__name__)
            canceled.set()
            raise


def run(args, cases):
    import transport

    folder = HERE / f"sim-relation-{args.scope}-{args.scene}-{args.seed}"
    canceled = threading.Event()
    lock = threading.Lock()
    models = set()

    def guard(name):
        with lock:
            models.add(name)
            if len(models) != 1:
                raise RuntimeError("Model changed")

    def worker(case):
        check_stop(canceled)
        try:
            with (
                tempfile.TemporaryDirectory(dir=ROOT, prefix="room-") as room,
                transport.server(Path(room)) as client,
            ):
                return observe(case, folder, client, room, guard, canceled)
        except Exception:
            canceled.set()
            raise

    check_stop(canceled)
    with transport.lease(HERE / "pilot.lock"):
        folder.mkdir(exist_ok=False)
        config = dict(
            clock="simulated",
            model=study.MODEL,
            effort="medium",
            scope=args.scope,
            seed=args.seed,
            scene=args.scene,
            cases=cases,
            files={
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in [Path(__file__), Path(study.__file__), Path(contexts.__file__)]
            },
        )
        (folder / "design.json").write_text(
            json.dumps(config, indent=2), encoding="utf8"
        )
        print(folder, flush=True)
        with ThreadPoolExecutor(max_workers=3) as pool:
            try:
                for i in range(0, len(cases), 3):
                    check_stop(canceled)
                    states = list(pool.map(worker, cases[i : i + 3]))
                    print(f"Block {i // 3 + 1}: {states}", flush=True)
            finally:
                canceled.set()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--scope", choices=["pilot", "full"], default="pilot")
    p.add_argument("--scene", choices=list(study.HISTORIES), default="window")
    p.add_argument("--seed", type=int, default=41)
    p.add_argument("--live", action="store_true")
    args = p.parse_args()
    cases = study.design(args.scope, args.seed, args.scene)
    print(json.dumps(describe(cases)), flush=True)
    if args.live:
        run(args, cases)
