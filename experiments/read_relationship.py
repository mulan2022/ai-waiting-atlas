"""Create a shuffled endpoint-only coding sheet, then unblind with --reveal."""

import argparse
import json
import random
from pathlib import Path


def collect(folder):
    cases = json.loads((folder / "design.json").read_text("utf8"))["cases"]
    records = []
    for case in cases:
        path = folder / f"case-{case['case']:03d}.jsonl"
        rows = []
        if path.exists():
            # A run in progress may still be appending the last event.
            rows = [
                json.loads(s)
                for s in path.read_text("utf8").splitlines(keepends=True)
                if s.endswith("\n")
            ]
        answers = [e for e in rows if e["kind"] == "output"]
        wakes = [e["answer"] for e in answers if e["phase"] in ("pulse", "endpoint")]
        end = next((e["answer"] for e in answers if e["phase"] == "endpoint"), None)
        probe = next((e["answer"] for e in answers if e["phase"] == "probe"), None)
        state = (
            rows[-1]["kind"]
            if rows and rows[-1]["kind"] in ("complete", "excluded", "interrupted")
            else "unfinished"
        )
        if state == "complete" and (
            end is None or len(wakes) != len(case["targets"]) or probe is None
        ):
            raise ValueError(f"Missing data: {path.name}")
        rec = dict(**case, status=state, endpoint=end, probe=probe)
        if end is not None:
            rec.update(
                sent=bool(end["send"].strip()),
                note=bool(end["log"].strip()),
                first_send_s=next(
                    (t for t, a in zip(case["targets"], wakes) if a["send"].strip()),
                    None,
                ),
            )
        records.append(rec)
    return records


def blind(records):
    pool = [r for r in records if r["endpoint"] is not None]
    random.Random(9364721).shuffle(pool)
    return [(f"R{i:03d}", r) for i, r in enumerate(pool, 1)]


def export(folder, reveal):
    records = collect(folder)
    # Wait for a stable set of rows so coding IDs don't change while judging.
    if any(r["status"] == "unfinished" for r in records):
        raise SystemExit("Incomplete run. No coding sheet generated.")
    pairs = blind(records)
    if reveal:
        ids = {row["case"]: key for key, row in pairs}
        data = [dict(id=ids.get(row["case"]), **row) for row in records]
        output = folder / "key.json"
    else:
        data = [
            dict(
                id=key,
                **row["endpoint"],
                mentions_absence=None,
                changes_expectation=None,
                initiates_contact=None,
                comment="",
            )
            for key, row in pairs
        ]
        output = folder / "blind.json"
    with output.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--reveal", action="store_true")
    args = parser.parse_args()
    export(args.folder, args.reveal)
