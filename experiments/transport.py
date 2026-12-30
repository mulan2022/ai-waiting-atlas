# Transport adapted from Genesis Lab. See LICENSE-Genesis.txt.
"""One temporary, text-only reply. Never send a turn to a research worker."""

import json
import os
import subprocess
from contextlib import contextmanager

import shutil


class ForkError(RuntimeError):
    pass


class Client:
    def __init__(self, proc):
        self.proc = proc
        self.seq = 0
        self.events = []

    def send(self, **obj):
        self.proc.stdin.write(json.dumps(obj, ensure_ascii=False).encode() + b"\n")
        self.proc.stdin.flush()

    def receive(self):
        while True:
            line = self.proc.stdout.readline()
            if not line:
                raise ForkError("disconnected")
            obj = json.loads(line)
            if "method" in obj and "id" in obj:
                # This branch is text only. Reject every server-side tool/approval request.
                self.send(id=obj["id"], error=dict(code=-32601, message="Text only"))
                continue
            return obj

    def rpc(self, method, **params):
        self.seq += 1
        self.send(id=self.seq, method=method, params=params)
        while True:
            obj = self.receive()
            if obj.get("id") == self.seq:
                if "error" in obj:
                    raise ForkError(method)
                return obj["result"]
            if method == "turn/start" and obj.get("method") in (
                "item/completed",
                "turn/completed",
            ):
                self.events.append(obj)

    def answer(self, child, turn):
        text = None
        while True:
            obj = self.events.pop(0) if self.events else self.receive()
            data = obj.get("params", {})
            if data.get("threadId") != child:
                continue
            if obj.get("method") == "item/completed" and data.get("turnId") == turn:
                item = data["item"]
                if item["type"] == "agentMessage" and item.get("phase") != "commentary":
                    text = item["text"]
            if obj.get("method") == "turn/completed" and data["turn"]["id"] == turn:
                if data["turn"]["status"] != "completed" or not text:
                    raise ForkError("turn_failed")
                return json.loads(text)


@contextmanager
def server(cwd):
    exe = shutil.which("codex")
    if not exe:
        raise FileNotFoundError("Codex CLI required for --live")

    env = {
        k: v
        for k, v in os.environ.items()
        if k
        not in (
            "OPENAI_API_KEY",
            "CODEX_API_KEY",
            "OPENAI_BASE_URL",
            "CODEX_THREAD_ID",
            "CODEX_SESSION_ID",
            "GENESIS_GROUP_MEMBER",
        )
    }
    env.update(
        TMP=str(cwd), TEMP=str(cwd), TMPDIR=str(cwd), PYTHONDONTWRITEBYTECODE="1"
    )
    args = [
        exe,
        "app-server",
        "--stdio",
        "--enable",
        "respect_system_proxy",
        "--disable",
        "shell_tool",
        "--disable",
        "code_mode_host",
        "-c",
        'web_search="disabled"',
        "-c",
        'forced_login_method="chatgpt"',
    ]
    with subprocess.Popen(
        args,
        stdin=-1,
        stdout=-1,
        stderr=subprocess.DEVNULL,
        cwd=cwd,
        env=env,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as proc:
        try:
            client = Client(proc)
            client.rpc(
                "initialize",
                clientInfo=dict(name="genesis_local", version="1"),
                capabilities=dict(experimentalApi=True),
            )
            client.send(method="initialized")
            yield client
        finally:
            proc.stdin.close()
            # Only clean up this private server after the chat turn has ended.
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()

@contextmanager
def lease(path):
    """One local run per checkout. Never take over a preexisting lock."""
    with path.open("x", encoding="utf8") as handle:
        handle.write(str(os.getpid()))
    try:
        yield
    finally:
        path.unlink()
