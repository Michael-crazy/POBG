"""PoB numbers from the PoE2 Build Assistant's engine (src/assistant_pob.py), with a stand-in engine
that speaks the trial server's protocol (JSON lines on stdio, a ready line first)."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from src import assistant_pob

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[2]

FAKE_SERVER = r'''
import json, sys
from pathlib import Path
args = sys.argv[1:]
print("engine log line", file=sys.stderr, flush=True)
if "--fail" in Path(args[args.index("--engine") + 1]).name:
    print(json.dumps({"event": "error", "error": "engine export is not the pinned commit"}), flush=True)
    sys.exit(1)
if "--die" in Path(args[args.index("--engine") + 1]).name:
    print("Traceback: lua51.dll not found", file=sys.stderr, flush=True)
    sys.exit(1)
print(json.dumps({"event": "ready", "engine_commit": "601768bd", "init_ms": 1}), flush=True)
for line in sys.stdin:
    request = json.loads(line)
    build = request.get("build")
    if build and not Path(build).is_file():
        print(json.dumps({"id": request["id"], "ok": False, "error": "no build file"}), flush=True)
        continue
    name = Path(build).stem if build else "Current"
    xml = Path(build).read_text(encoding="utf-8") if build else ""
    print(json.dumps({"id": request["id"], "ok": True, "elapsed_ms": 3.5, "build_name": name,
                      "source": "explicit" if build else "live", "path": build, "unsaved": not build,
                      "skill": {"dps_source": "player", "main_skill": "Fireball", "minion_skill": None},
                      "baseline": {"DPS": 1200.5 if "Fireball" in xml or not build else 0, "CombinedDPS": 1200.5,
                                   "TotalEHP": 5400, "Life": 1800, "EnergyShield": 0, "Mana": 300,
                                   "FireResist": 75, "ColdResist": 40, "LightningResist": -10, "ChaosResist": 0,
                                   "resists": {"Fire": {"value": 75, "max": 75, "total": 90, "overcap": 15}},
                                   "attributes": {"Str": {"value": 20, "required": 30, "gap": 10}},
                                   "requirements_met": False}}), flush=True)
'''


@pytest.fixture
def engine(tmp_path, monkeypatch):
    backend, pob = tmp_path / "backend", tmp_path / "PoB"
    backend.mkdir()
    pob.mkdir()
    (backend / "pob_server.py").write_text(FAKE_SERVER, encoding="utf-8")
    monkeypatch.setenv("POE2_ASSISTANT_BACKEND", str(backend))
    monkeypatch.setenv("POE2_ASSISTANT_ENGINE", str(pob))
    monkeypatch.delenv("POE2_ASSISTANT_POB_USER_DIR", raising=False)
    monkeypatch.setenv("POE2_ASSISTANT_PYTHON", sys.executable)
    monkeypatch.setattr(assistant_pob, "_server", None)
    yield tmp_path
    if assistant_pob._server is not None:
        assistant_pob._server.close()


def test_the_build_open_in_pob(engine):
    result = assistant_pob.current_build()
    assert result["build"] == {"name": "Current", "source": "live", "path": None, "unsaved": True}
    assert result["metrics"]["DPS"] == 1200.5 and result["metrics"]["TotalEHP"] == 5400
    assert result["metrics"]["LightningResist"] == -10
    assert result["resistances"] == {"Fire": {"value": 75, "max": 75, "overcap": 15}}
    assert result["attributes"]["Str"]["gap"] == 10 and result["requirements_met"] is False
    assert result["skill"]["main_skill"] == "Fireball" and result["engine"]["commit"] == "601768bd"


def test_a_build_code_goes_through_a_temporary_file(engine):
    result = assistant_pob.calculate_xml("<PathOfBuilding2><Skill nameSpec='Fireball'/></PathOfBuilding2>")
    assert result["metrics"]["DPS"] == 1200.5
    assert result["build"]["source"] == "code" and result["build"]["path"] is None
    assert result["build"]["name"] == "POBG"
    again = assistant_pob.current_build()          # the same engine process answers, back on PoB's build
    assert again["build"]["source"] == "live"


def test_an_engine_that_refuses_to_start(engine, monkeypatch):
    monkeypatch.setenv("POE2_ASSISTANT_ENGINE", str(engine / "PoB--fail"))
    with pytest.raises(assistant_pob.EngineFailed, match="not the pinned commit"):
        assistant_pob.current_build()


def test_an_engine_that_dies_reports_its_log(engine, monkeypatch):
    monkeypatch.setenv("POE2_ASSISTANT_ENGINE", str(engine / "PoB--die"))
    with pytest.raises(assistant_pob.EngineFailed, match="lua51.dll not found"):
        assistant_pob.current_build()


def test_without_the_assistant_nothing_starts(monkeypatch):
    monkeypatch.delenv("POE2_ASSISTANT_BACKEND", raising=False)
    monkeypatch.setattr(assistant_pob, "_server", None)
    assert assistant_pob.available() is False
    with pytest.raises(assistant_pob.EngineFailed, match="PoE2 Build Assistant"):
        assistant_pob.current_build()


def test_export_adds_pob_numbers_and_the_tools_answer(engine):
    from src.tools import mcp_server
    from src.tools.pob_export import encode_code
    code = encode_code("<PathOfBuilding2><Skill nameSpec='Fireball'/></PathOfBuilding2>")
    assert mcp_server.pob_calculate(code)["metrics"]["TotalEHP"] == 5400
    current = mcp_server.pob_current_build()
    assert current["build"]["source"] == "live"
    assert current["skill"]["main_skill_zh_tw"] == "火球"       # from the data, not the engine
    with pytest.raises(Exception, match="not a PoB build code"):
        mcp_server.pob_calculate("not a code")
    listed = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(ROOT)!r}); import json, src.tools.mcp_server as m; "
                             "print(json.dumps([t.name for t in m.server._tool_manager.list_tools()]))"],
                            capture_output=True, text=True, check=True, cwd=ROOT)
    assert {"pob_current_build", "pob_calculate"} <= set(json.loads(listed.stdout))


def test_without_the_engine_the_tool_list_is_upstream_s(monkeypatch):
    env = {k: v for k, v in os.environ.items() if not k.startswith("POE2_ASSISTANT")}
    listed = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(ROOT)!r}); import json, src.tools.mcp_server as m; "
                             "print(json.dumps([t.name for t in m.server._tool_manager.list_tools()]))"],
                            capture_output=True, text=True, check=True, cwd=ROOT, env=env)
    assert not {"pob_current_build", "pob_calculate"} & set(json.loads(listed.stdout))
