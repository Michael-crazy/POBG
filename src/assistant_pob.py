"""
assistant_pob.py — numbers from the PoE2 Build Assistant's resident Path of Building engine.

POBG does not compute damage or survival. When it runs inside the PoE2 Build Assistant package, the
assistant's resident PoB engine (its trial server, `pob_server.py`) does: the build open in PoB right now
(unsaved edits included, from PoB's live snapshot; PoB closed: the build file it opened last), or a
build code that export_pob made. Configured by environment variables, all set by the package's launcher:

    POE2_ASSISTANT_BACKEND        the assistant's backend scripts folder (holds pob_server.py)
    POE2_ASSISTANT_ENGINE         the pinned PoB the engine runs (holds src/ and runtime/)
    POE2_ASSISTANT_POB_USER_DIR   optional: PoB's user folder (Settings.xml, Builds, Assistant/live)
    POE2_ASSISTANT_PYTHON         optional: the Python that runs the engine (default: this one)

Without the first two, available() is False and the tools that need the engine say so.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

START_TIMEOUT = 60          # engine start and first build load, seconds
METRICS = ("DPS", "CombinedDPS", "TotalEHP", "Life", "EnergyShield", "Mana",
           "FireResist", "ColdResist", "LightningResist", "ChaosResist")
NOT_CONFIGURED = ("PoB numbers need the PoE2 Build Assistant's engine (POE2_ASSISTANT_BACKEND and "
                  "POE2_ASSISTANT_ENGINE); this POBG runs without it.")


class EngineFailed(RuntimeError):
    """The engine could not start or answer."""


def available() -> bool:
    return bool(os.environ.get("POE2_ASSISTANT_BACKEND") and os.environ.get("POE2_ASSISTANT_ENGINE"))


class TrialServer:
    """One resident engine process, started on first use; requests are answered in order."""

    def __init__(self, backend: Path, engine: Path, user_dir: Path | None = None, python: str = sys.executable):
        self.command = [python, "-B", str(Path(backend) / "pob_server.py"), "--engine", str(Path(engine).resolve())]
        if user_dir:
            self.command += ["--pob-user-dir", str(Path(user_dir).resolve())]
        self.process: subprocess.Popen | None = None
        self.log = Path(tempfile.gettempdir()) / "pobg-pob-engine.log"
        self.ready: dict | None = None
        self.lock = threading.Lock()
        self.next_id = 0

    def _start(self) -> None:
        # stdout carries only protocol lines; the engine's log (stderr) goes to a file, read only on failure
        with self.log.open("w", encoding="utf-8") as log:
            self.process = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
                                            encoding="utf-8", cwd=str(Path(self.command[3]).parent),
                                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        line = self._read_line(START_TIMEOUT)
        ready = json.loads(line)
        if ready.get("event") != "ready":
            self.close()
            raise EngineFailed(ready.get("error") or f"unexpected first line: {line[:200]}")
        self.ready = ready

    def _read_line(self, timeout: float) -> str:
        result: list[str] = []
        reader = threading.Thread(target=lambda: result.append(self.process.stdout.readline()), daemon=True)
        reader.start()
        reader.join(timeout)
        if not result or not result[0]:
            self.close()
            tail = self.log.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-3:]                 if self.log.exists() else []
            raise EngineFailed("the PoB engine stopped or did not answer" + (f": {' | '.join(tail)}" if tail else ""))
        return result[0]

    def request(self, payload: dict, timeout: float = START_TIMEOUT) -> dict:
        with self.lock:
            if self.process is None or self.process.poll() is not None:
                self._start()
            self.next_id += 1
            self.process.stdin.write(json.dumps({**payload, "id": self.next_id}, ensure_ascii=False) + "\n")
            self.process.stdin.flush()
            answer = json.loads(self._read_line(timeout))
        if not answer.get("ok", True):
            raise EngineFailed(answer.get("error") or "the PoB engine refused the request")
        return answer

    def close(self) -> None:
        if self.process is not None:
            try:
                self.process.kill()
            except OSError:
                pass
            self.process = None


_server: TrialServer | None = None
_server_lock = threading.Lock()


def server() -> TrialServer:
    global _server
    with _server_lock:
        if _server is None:
            if not available():
                raise EngineFailed(NOT_CONFIGURED)
            user_dir = os.environ.get("POE2_ASSISTANT_POB_USER_DIR")
            _server = TrialServer(Path(os.environ["POE2_ASSISTANT_BACKEND"]), Path(os.environ["POE2_ASSISTANT_ENGINE"]),
                                  Path(user_dir) if user_dir else None,
                                  os.environ.get("POE2_ASSISTANT_PYTHON") or sys.executable)
    return _server


def summarize(loaded: dict) -> dict:
    """What a player asks about: DPS and how it is taken, EHP, life, resistances, attributes."""
    metrics = loaded.get("baseline") or {}
    resists = metrics.get("resists") or {}
    return {
        "build": {"name": loaded.get("build_name"), "source": loaded.get("source"), "path": loaded.get("path"),
                  "unsaved": loaded.get("unsaved")},
        "skill": loaded.get("skill"),
        "metrics": {key: metrics.get(key) for key in METRICS if key in metrics},
        "resistances": {name: {k: row.get(k) for k in ("value", "max", "overcap")} for name, row in resists.items()},
        "attributes": metrics.get("attributes"),
        "requirements_met": metrics.get("requirements_met"),
        "engine": {"commit": (server().ready or {}).get("engine_commit"), "elapsed_ms": loaded.get("elapsed_ms")},
        "how": ("Numbers from the pinned Path of Building engine of the PoE2 Build Assistant, the way PoB's side bar "
                "shows them: DPS is the main skill's (a minion's when the main skill summons one), not Full DPS; "
                "TotalEHP is PoB's effective hit pool; resistances are after the penalty of the build's settings."),
    }


def current_build() -> dict:
    """The build open in PoB now (live, unsaved edits included), or PoB's last build file."""
    return summarize(server().request({"cmd": "load"}))


def calculate_xml(xml: str, name: str = "POBG") -> dict:
    """A build given as PoB XML (a decoded build code). The engine reads it from a temporary file."""
    folder = Path(tempfile.mkdtemp(prefix="pobg-"))
    path = folder / f"{name}.xml"
    try:
        path.write_text(xml, encoding="utf-8")
        loaded = server().request({"cmd": "load", "build": str(path)})
    finally:
        path.unlink(missing_ok=True)
        folder.rmdir()
    result = summarize(loaded)
    result["build"].update(path=None, source="code")
    return result


WORKFLOW_NOTE = (
    " With the PoE2 Build Assistant's PoB engine, damage and survival are calculated after all: export_pob's "
    "`pob_numbers` (and pob_calculate) give PoB's DPS, TotalEHP, Life and resistances for the code; report them as "
    "Path of Building's numbers for that code (gear at the target values), instead of saying they are not "
    "calculated. pob_current_build gives the numbers of the build open in the player's PoB.")


def install(server=None) -> None:
    """With the engine configured, tell the model that numbers are available (instructions and workflow)."""
    if not available():
        return
    from src.tools import build_workflow

    build_workflow.BUILD_WORKFLOW += WORKFLOW_NOTE
    if server is not None and server._lowlevel_server.instructions:
        server._lowlevel_server.instructions += WORKFLOW_NOTE
