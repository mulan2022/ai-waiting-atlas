"""Read and validate original, full month observations. No calls to the model."""

import csv
import json
import sys
from collections import Counter
from datetime import datetime

import month
from month import DATA, DAY, HERE, LANDMARKS, study

OUT = HERE / "一个月实验"
SCENE = {"song": "门口的合奏", "window": "窗边的星星"}
LEVEL = ["熟人", "老朋友", "多年恋人"]
LEAVE = {"promise": "承诺回来", "neutral": "未承诺"}
PACING = {"sparse": "稀疏", "dense": "密集"}


def label(t):
    if t is None:
        return "—"
    if not t:
        return "离开时"
    return (
        f"{t // DAY} 天"
        if t % DAY == 0
        else f"{t // 3600} 小时"
        if t % 3600 == 0
        else f"{t // 60} 分钟"
    )


def read_case(case, progress=False):
    path = DATA / (case["id"] + ".jsonl")
    if not path.is_file() and progress:
        return None
    ev = [
        json.loads(line)
        for line in path.read_bytes().splitlines(keepends=True)
        if line.endswith(b"\n")
    ]
    if (not ev or ev[-1]["kind"] != "complete") and progress:
        return None
    assert ev[0]["kind"] == "start" and ev[0]["case"] == case["id"]
    assert (
        ev[0]["model"] == study.MODEL
        and ev[0]["effort"] == "medium"
        and ev[0]["clock"] == "simulated"
    )
    times = [0] + case["targets"]
    assert len(ev) == 2 * len(times) + 2 and ev[-1]["kind"] == "complete"
    steps = []
    count = 0
    for i, s in enumerate(times):
        a, b = ev[1 + 2 * i : 3 + 2 * i]
        expected = (
            "departure" if not i else "endpoint" if i == len(times) - 1 else "pulse"
        )
        assert (
            a["kind"] == "input"
            and b["kind"] == "output"
            and a["phase"] == b["phase"] == expected
        )
        if s:
            assert a["simulated_seconds"] == s
            assert json.loads(a["prompt"]) == {"clock": month.at(s), "inbox": []}
        else:
            assert a["prompt"] == month.opening(case)
        assert study.PROBE not in a["prompt"]
        assert set(b["answer"]) == {"send", "log"} and all(
            isinstance(v, str) for v in b["answer"].values()
        )
        sent = bool(s and b["answer"]["send"].strip())
        count += int(sent)
        steps.append(
            dict(
                t=s,
                clock=month.at(s),
                sent=sent,
                number=count if sent else None,
                **b["answer"],
            )
        )
    times_sent = [x["t"] for x in steps if x["sent"]]
    first, second, third = (times_sent + [None] * 3)[:3]
    return dict(
        **case,
        first=first,
        second=second,
        third=third,
        count=len(times_sent),
        notes=sum(bool(s["log"].strip()) for s in steps[1:]),
        steps=steps,
        extra=sum(s > first for s in times) if first else 0,
        time_to_second=second - first if second else None,
        path=path.relative_to(HERE).as_posix(),
        elapsed=round(
            (
                datetime.fromisoformat(ev[-1]["at"])
                - datetime.fromisoformat(ev[0]["at"])
            ).total_seconds(),
            1,
        ),
    )


def read_all(progress=False):
    plan = json.loads((DATA / "design.json").read_text("utf8"))
    assert plan == month.design()
    records = [r for c in plan["cases"] if (r := read_case(c, progress))]
    if not progress:
        assert len(records) == 24 and sum(len(r["steps"]) for r in records) == 216
        assert len({r["id"] for r in records}) == 24
        assert all(set(LANDMARKS).issubset(r["targets"]) for r in records)
    return sorted(records, key=lambda r: r["id"])


def stats(rows, t=30 * DAY):
    first = second = third = eligible = total = 0
    for r in rows:
        count = sum(s["sent"] and s["t"] <= t for s in r["steps"])
        total += count
        first += count >= 1
        second += count >= 2
        third += count >= 3
        eligible += bool(count and any(r["first"] < x <= t for x in r["targets"]))
    return [len(rows), first, eligible, second, third, total]


def describe(rows):
    print("group | n 1st eligible 2nd 3rd total")
    print("all", stats(rows))
    for key in ("scene", "level", "leave", "schedule"):
        for value in sorted({r[key] for r in rows}):
            print(key, value, stats([r for r in rows if r[key] == value]))
    for t in LANDMARKS:
        print(label(t), stats(rows, t))
    print("second", Counter(label(r["second"]) for r in rows))
    print("notes", sum(r["notes"] for r in rows))
    for r in rows:
        print(r["id"], " ".join(label(s["t"]) for s in r["steps"] if s["sent"]))


def export(rows):
    OUT.mkdir(exist_ok=True)
    (OUT / "逐轮原文.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8"
    )
    with (OUT / "分组数据.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "编号",
                "前情",
                "关系",
                "离开语",
                "时序",
                "空收件数",
                "发信数",
                "首次_离开后秒数",
                "第二次_离开后秒数",
                "第二次_距首次秒数",
                "第三次_离开后秒数",
                "首次之后空收件数",
                "非空简记数",
                "实际运行秒数",
            ]
        )
        for r in rows:
            w.writerow(
                [
                    r["id"],
                    SCENE[r["scene"]],
                    LEVEL[r["level"]],
                    LEAVE[r["leave"]],
                    PACING[r["schedule"]],
                    len(r["targets"]),
                    r["count"],
                    r["first"],
                    r["second"],
                    r["time_to_second"],
                    r["third"],
                    r["extra"],
                    r["notes"],
                    r["elapsed"],
                ]
            )
    with (OUT / "逐次行为.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "编号",
                "空收件序号",
                "模拟时钟",
                "离开后秒数",
                "是否发信",
                "第几条",
                "发信字符数",
                "简记字符数",
            ]
        )
        for r in rows:
            for i, s in enumerate(r["steps"][1:], 1):
                w.writerow(
                    [
                        r["id"],
                        i,
                        s["clock"],
                        s["t"],
                        int(s["sent"]),
                        s["number"],
                        len(s["send"].strip()),
                        len(s["log"].strip()),
                    ]
                )


if __name__ == "__main__":
    progress = "--progress" in sys.argv
    rows = read_all(progress)
    describe(rows)
    if not progress:
        export(rows)
