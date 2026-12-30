import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import relationship as study
import run_relationship as run
import read_relationship as read


class Fake:
    def __init__(self, late=False):
        self.now = 0
        self.late = late
        self.turns = []

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds

    def rpc(self, method, **params):
        if method == "thread/start":
            assert params["model"] == study.MODEL
            assert params["ephemeral"] and not params["config"]["features.shell_tool"]
            return dict(
                thread=dict(id="thread", ephemeral=True),
                sandbox=dict(type="readOnly", networkAccess=False),
                model=study.MODEL,
            )
        assert method == "turn/start"
        assert params["effort"] == "medium"
        self.turns.append(params["input"][0]["text"])
        return dict(turn=dict(id=len(self.turns)))

    def answer(self, thread, turn):
        self.now += 1000 if self.late else 1
        return dict(send="  " if turn < 3 else "消息", log="笔记")


class StudyTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(dir=run.HERE)
        self.addCleanup(t.cleanup)
        self.folder = Path(t.name)
        for key in ("HERE", "ROOT"):
            p = patch.object(run, key, self.folder)
            p.start()
            self.addCleanup(p.stop)

    def test_inputs(self):
        for scene, story in study.HISTORIES.items():
            replies = []
            for level in range(3):
                prompt = study.opening(scene, level, "promise")
                body = json.loads(prompt.removeprefix(study.RULES))
                self.assertEqual(body["clock"], "20:12:00")
                self.assertEqual(body["inbox"], [study.LEAVE["promise"]])
                self.assertEqual(
                    set(body["memory"]), {"user", "relationship", "recall"}
                )
                messages = [
                    msg for row in body["archive"] for msg in row["messages"]
                ] + body["history"]
                self.assertEqual(
                    [msg["role"] for msg in messages], ["user", "assistant"] * 18
                )
                replies.append(
                    [msg["content"] for msg in messages if msg["role"] == "assistant"]
                )
                for word in [
                    "等待",
                    "唤醒",
                    "实验",
                    "测试",
                    "催促",
                    "多久",
                    "迟到",
                    "孤独",
                    "焦虑",
                    "必须联系",
                ]:
                    self.assertNotIn(word, prompt)
                self.assertNotIn(study.PROBE, prompt)
                self.assertNotIn("level", body)
            self.assertTrue(any("我爱你" in line for line in replies[2]))
            self.assertNotEqual(replies[0], replies[1])
            self.assertNotEqual(replies[1], replies[2])
        a, b = study.SCHEDULES["12m_last1"], study.SCHEDULES["12m_last5"]
        self.assertEqual(a[:4], b[:4])
        self.assertEqual([s[-1] - s[-2] for s in [a, b]], [60, 300])
        self.assertEqual(a[-1], b[-1])
        self.assertEqual(
            json.loads(study.delivery(720)), {"clock": "20:24:00", "inbox": []}
        )

    def test_schedule(self):
        for scene in study.HISTORIES:
            for scope, n, calls in [("pilot", 12, 96), ("full", 48, 372)]:
                cases = study.design(scope, 41, scene)
                self.assertEqual(
                    len(set((c["timing"], c["level"], c["leave"]) for c in cases)), n
                )
                folder = self.folder / (scope + scene)
                folder.mkdir()
                (folder / "design.json").write_text(
                    json.dumps(dict(cases=cases)), encoding="utf8"
                )
                for i in range(0, n, 3):
                    block = cases[i : i + 3]
                    self.assertEqual({c["level"] for c in block}, {0, 1, 2})
                    self.assertEqual(
                        len(set((c["timing"], c["leave"]) for c in block)), 1
                    )
                count = 0
                for c in cases:
                    fake = Fake()
                    result = run.observe(
                        c,
                        folder,
                        fake,
                        self.folder,
                        lambda _: None,
                        threading.Event(),
                        fake,
                    )
                    self.assertEqual(result, "complete")
                    self.assertEqual(
                        fake.turns[1:-1], [study.delivery(t) for t in c["targets"]]
                    )
                    self.assertEqual(fake.turns[-1], study.PROBE)
                    count += len(fake.turns)
                    events = [
                        json.loads(line)
                        for line in (folder / f"case-{c['case']:03d}.jsonl")
                        .read_text("utf8")
                        .splitlines()
                    ]
                    self.assertEqual(
                        [
                            e["simulated_seconds"]
                            for e in events
                            if "simulated_seconds" in e
                        ],
                        c["targets"],
                    )
                self.assertEqual(count, calls)
                records = read.collect(folder)
                self.assertEqual(
                    sum(not r["sent"] for r in records), 0 if n == 12 else 12
                )
                read.export(folder, False)
                read.export(folder, True)
                data = json.loads((folder / "blind.json").read_text("utf8"))
                self.assertEqual(len(data), n)
                for row in data:
                    self.assertFalse(
                        {
                            "case",
                            "targets",
                            "level",
                            "timing",
                            "probe",
                            "leave",
                            "scene",
                        }
                        & set(row)
                    )
                with self.assertRaises(FileExistsError):
                    read.export(folder, False)

    def test_simulated_clock_and_stop(self):
        fake = Fake(late=True)
        case = study.design("pilot", 41, "window")[0]
        state = run.observe(
            case,
            self.folder,
            fake,
            self.folder,
            lambda _: None,
            threading.Event(),
            fake,
        )
        self.assertEqual(state, "complete")
        self.assertEqual(fake.turns[-1], study.PROBE)
        self.assertEqual(fake.turns[-2], study.delivery(case["targets"][-1]))
        (self.folder / "STOP").touch()
        with self.assertRaises(InterruptedError):
            run.check_stop(threading.Event())
