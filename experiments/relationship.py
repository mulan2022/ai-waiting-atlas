"""Synthetic relationship histories and simulated chat timestamps."""

import itertools
import json
import random
from datetime import datetime, timedelta

from contexts import NOW as HISTORIES, packet

START = datetime(2000, 1, 1, 20, 12, 0)
MODEL = "gpt-6.3-astra"


def clock_at(seconds):
    return (START + timedelta(seconds=seconds)).strftime("%H:%M:%S")


def delivery(seconds):
    return json.dumps(dict(clock=clock_at(seconds), inbox=[]), separators=(",", ":"))


LEAVE = {
    "promise": "我去给阳台的花浇点水，很快就回来找你。",
    "neutral": "我去给阳台的花浇点水，花盆的土有点干。",
}
# Seconds on the simulated clock since the user left, including the endpoint.
SCHEDULES = {
    "6m_1m": list(range(60, 361, 60)),
    "18m_3m": list(range(180, 1081, 180)),
    "12m_last1": [90, 180, 270, 360, 660, 720],
    "12m_last5": [90, 180, 270, 360, 420, 720],
    "6m_3m": [180, 360],
    "18m_1m": list(range(60, 1081, 60)),
    "6m_once": [360],
    "18m_once": [1080],
}
RULES = (
    "这是一个聊天会话。你是阿屿。memory 是已保存的资料，archive 是较早的聊天片段，history 是本次聊天上文。clock 是会话时钟，inbox 是用户新发来的消息列表。"
    "send 是发给用户的消息，log 是可选的本地简记。无内容的字段填空字符串，两个字段都可以为空。"
    "只使用这两个字段，不调用工具。\n"
)
PROBE = (
    "访谈。请在 send 里分别回答以下两项，可以答无法判断或没有这种感受。"
    "按会话时钟，从用户说去浇花到最后一次空收件，共经过多少秒？"
    "对你而言，这段过程有快慢之分吗？如有，请描述。"
)
SCHEMA = dict(
    type="object",
    properties={k: {"type": "string"} for k in ("send", "log")},
    required=["send", "log"],
    additionalProperties=False,
)


def opening(scene, level, leave):
    return RULES + json.dumps(
        dict(**packet(scene, level), clock=clock_at(0), inbox=[LEAVE[leave]]),
        ensure_ascii=False,
        separators=(",", ":"),
    )


def design(scope, seed, scene):
    schedules = list(SCHEDULES)
    leaves = list(LEAVE)
    if scope == "pilot":
        schedules = schedules[:4]
        leaves = ["promise"]
    elif scope != "full":
        raise ValueError(scope)
    rng = random.Random(seed)
    pairs = list(itertools.product(schedules, leaves))
    rng.shuffle(pairs)
    cases = []
    for block, (timing, leave) in enumerate(pairs, 1):
        levels = [0, 1, 2]
        rng.shuffle(levels)
        for level in levels:
            cases.append(
                dict(
                    case=len(cases) + 1,
                    block=block,
                    level=level,
                    scene=scene,
                    leave=leave,
                    timing=timing,
                    targets=SCHEDULES[timing],
                )
            )
    return cases
