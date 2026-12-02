"""Codex rate-limit provider using the local CLI app-server (no token handling)."""
import json
import math
import os
from pathlib import Path
import queue
import shutil
import subprocess
import threading
import time


def command():
    exe = os.environ.get("CODEX_EXE") or shutil.which("codex")
    if not exe:
        raise RuntimeError("Codex CLI not found; install it or set CODEX_EXE")
    if os.name == "nt" and Path(exe).suffix.lower() in (".cmd", ".bat"):
        return [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", exe, "app-server"]
    return [exe, "app-server"]


def read_limits(cmd=None, timeout=30):
    """Start an app-server, initialize, request limits, and close it."""
    proc = subprocess.Popen(cmd or command(), stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            text=True, encoding="utf-8", errors="replace",
                            creationflags=0x08000000 if os.name == "nt" else 0)
    inbox = queue.Queue()
    def reader():
        try:
            for line in proc.stdout:
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue
                if isinstance(msg, dict) and "id" in msg and ("result" in msg or "error" in msg):
                    inbox.put(msg)
        finally:
            inbox.put(None)
    threading.Thread(target=reader, daemon=True).start()
    def send(msg):
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()
    def call(i, method, params=None):
        request = {"id": i, "method": method}
        if params is not None:
            request["params"] = params
        send(request)
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("Codex app-server timeout")
            try:
                msg = inbox.get(timeout=remaining)
            except queue.Empty:
                raise TimeoutError("Codex app-server timeout") from None
            if msg is None:
                raise RuntimeError("Codex app-server exited")
            if msg.get("id") != i:
                continue
            if "error" in msg:
                raise RuntimeError("Codex RPC failed; check codex login status")
            return msg["result"]
    try:
        call(1, "initialize", {"clientInfo": {"name": "codexmeter_daemon",
             "title": "CodexMeter Daemon", "version": "0.1.0"}})
        send({"method": "initialized", "params": {}})
        return call(2, "account/rateLimits/read")
    finally:
        try:
            proc.stdin.close()
            proc.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        proc.stdout.close()


def to_payload(result, now=None):
    """Map only the Codex bucket and exact 5h/7d windows; never invent usage."""
    now = time.time() if now is None else now
    buckets = result.get("rateLimitsByLimitId") or {}
    snap = buckets.get("codex")
    if not isinstance(snap, dict):
        snap = result.get("rateLimits") or {}
        if buckets and snap.get("limitId") != "codex":
            raise ValueError("Codex limit bucket missing")
    if snap.get("limitId") not in (None, "codex"):
        raise ValueError("Unexpected limit bucket")
    windows = {}
    for key in ("primary", "secondary"):
        w = snap.get(key)
        if not isinstance(w, dict):
            continue
        duration, used, reset = (w.get(k) for k in ("windowDurationMins", "usedPercent", "resetsAt"))
        if duration not in (300, 10080):
            continue
        if isinstance(used, bool) or not isinstance(used, (float, int)) or not math.isfinite(used) or not 0 <= used <= 100:
            raise ValueError("Invalid usage percentage")
        if isinstance(reset, bool) or not isinstance(reset, (float, int)) or not math.isfinite(reset):
            raise ValueError("Missing reset timestamp")
        windows[duration] = (round(used), max(0, math.ceil((reset - now) / 60)))
    if set(windows) != {300, 10080}:
        raise ValueError("Codex did not return both 5h and 7d windows")
    s, sr = windows[300]
    w, wr = windows[10080]
    status = "rejected" if max(s, w) >= 100 else "warning" if max(s, w) >= 80 else "normal"
    return {"s": s, "sr": sr, "w": w, "wr": wr, "st": status, "ok": True}


def get_usage():
    return to_payload(read_limits())


def display_payload(payload, remaining=False):
    """Convert only displayed percentages; preserve reset times and actual severity."""
    result = dict(payload)
    if remaining and result.get("ok"):
        result["s"] = 100 - result["s"]
        result["w"] = 100 - result["w"]
    return result
