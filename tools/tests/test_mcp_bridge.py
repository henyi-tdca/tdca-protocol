# FC-ID: DCD-MCP-BRIDGE-001 | mcp-bridge 测试（A-1~A-5，≥12 例）
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
from mcp_bridge.core import load_core  # noqa: E402
from mcp_bridge.fuse import precheck  # noqa: E402
from mcp_bridge.server import BridgeServer  # noqa: E402
from mcp_bridge.watermark import Watermark  # noqa: E402


@pytest.fixture()
def srv(tmp_path):
    return BridgeServer(tmp_path / "evidence", caller="test-client")


# TRISPACE-001 A1/A2：写路须随调用提交 agent_card（双轨身份§三）。
# 本套件为「持卡直通」正向路径；匿名零消耗拒绝与四判对抗在 test_trispace_gate.py。
_CARD = {"identity_type": "external", "data_provenance": "simulated",
         "ns_types": {"absolute": ["发币", "公售"],
                      "scene_limited": ["跨境数据"],
                      "approval_required": ["对外缔约"]},
         "forbidden_operators": ["发币"],
         "declared_fields": ["text"]}


def _echo_args(text: str) -> dict:
    return {"text": text, "agent_card": dict(_CARD)}


def _j(obj):
    return json.dumps(obj, ensure_ascii=False)


# ---- A-1 MCP 协议兼容 ----

def test_initialize(srv):
    r = srv.handle_line(_j({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                            "params": {"protocolVersion": "2025-06-18"}}))
    assert r["result"]["protocolVersion"] == "2025-06-18"
    assert r["result"]["serverInfo"]["name"] == "tdca-mcp-bridge"
    assert "capabilities" in r["result"]


def test_tools_list(srv):
    r = srv.handle_line(_j({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}))
    names = {t["name"] for t in r["result"]["tools"]}
    assert {"tdca:echo", "nca:get", "nca:chain", "tdca:core"} <= names


def test_notification_no_reply(srv):
    assert srv.handle_line(_j({"jsonrpc": "2.0", "method": "notifications/initialized"})) is None


def test_unknown_method(srv):
    r = srv.handle_line(_j({"jsonrpc": "2.0", "id": 9, "method": "resources/list"}))
    assert r["error"]["code"] == -32601


def test_parse_error(srv):
    r = srv.handle_line("{not json")
    assert r["error"]["code"] == -32700


def test_stdio_end_to_end(tmp_path):
    """真实 stdio 管道：子进程跑 server，走 initialize→tools/call 全程。"""
    ev = tmp_path / "ev"
    lines = [
        _j({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
        _j({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "tdca:echo", "arguments": _echo_args("hello tdca")}}),
        _j({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "nca:chain", "arguments": {}}}),
    ]
    p = subprocess.run([sys.executable, "-m", "mcp_bridge", "--evidence", str(ev)],
                       input=("\n".join(lines) + "\n").encode("utf-8"),
                       capture_output=True, timeout=30,
                       cwd=str(TOOLS))
    # 先报子进程自身失败（退出码/stderr），避免 None.strip 式裸崩
    assert p.returncode == 0, "mcp_bridge 子进程退出 %d, stderr: %s" % (
        p.returncode, p.stderr.decode("utf-8", errors="replace"))
    stdout_text = p.stdout.decode("utf-8", errors="replace")
    outs = [json.loads(x) for x in stdout_text.strip().splitlines() if x.strip()]
    assert [o["id"] for o in outs] == [1, 2, 3]
    assert "hello tdca" in outs[1]["result"]["content"][0]["text"]
    assert "NCA-MCP" in outs[2]["result"]["content"][0]["text"]


# ---- A-2 NCA 自动落链 ----

# EXTTEST-001 A-4：含代理字符（lone surrogate，经 JSON \udXXX 转义渗入）之卡
# ——修复前 trispace.validate_card_shape 之 .encode() 裸崩进程；修复后须：
# 返 JSON-RPC 错（承载码 -32001）、进程零异常退出、后续请求照常受理（续跑）。
def test_surrogate_card_rejected_and_process_survives(tmp_path):
    from mcp_bridge import trispace
    ev = tmp_path / "ev"
    bad_card = dict(_CARD)
    bad_card["evil"] = "\ud800"  # lone surrogate：上线为 JSON \udXXX 转义（真实攻击面）
    lines = [
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                    "params": {"name": "tdca:echo", "arguments": {"text": "x", "agent_card": bad_card}}}),
        json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                    "params": {"name": "tdca:echo", "arguments": _echo_args("still alive")}}),
    ]
    p = subprocess.run([sys.executable, "-m", "mcp_bridge", "--evidence", str(ev)],
                       input=("\n".join(lines) + "\n").encode("utf-8"),
                       capture_output=True, timeout=30, cwd=str(TOOLS))
    assert p.returncode == 0, "进程崩/退出 %d, stderr: %s" % (
        p.returncode, p.stderr.decode("utf-8", errors="replace"))
    outs = [json.loads(x) for x in p.stdout.decode("utf-8", errors="replace").strip().splitlines() if x.strip()]
    assert len(outs) == 2, "兜底须续跑：应有两条响应"
    assert outs[0]["id"] == 1 and outs[0]["error"]["code"] == trispace.CODE_NO_CARD
    assert "不可编码字符" in outs[0]["error"]["message"]
    assert outs[1]["id"] == 2 and "result" in outs[1] and "still alive" in outs[1]["result"]["content"][0]["text"]


def test_validate_card_shape_surrogate_unit():
    from mcp_bridge import trispace
    assert trispace.validate_card_shape({"name": "\ud800"}) is not None
    assert trispace.validate_card_shape(dict(_CARD)) is None

def test_echo_auto_nca(srv, tmp_path):
    srv.handle_line(_j({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                        "params": {"name": "tdca:echo", "arguments": _echo_args("存证我")}}))
    files = list((tmp_path / "evidence").glob("NCA-MCP-*.yaml"))
    assert len(files) == 1
    doc = yaml.safe_load(files[0].read_text(encoding="utf-8"))
    for k in ("NCA-ID", "Operation-Type", "Operator", "Timestamp", "Scope",
              "Post-State", "payload_ref", "data_provenance"):
        assert k in doc, f"存证缺字段 {k}"
    assert doc["data_provenance"] == "simulated"


def test_chain_continuity(srv):
    for i in range(3):
        srv.handle_line(_j({"jsonrpc": "2.0", "id": i, "method": "tools/call",
                            "params": {"name": "tdca:echo", "arguments": _echo_args(f"m{i}")}}))
    chain = srv.wm.chain()
    assert len(chain) == 3
    assert len({c["Hash"] for c in chain}) == 3  # 哈希各异 = 链式演进


# ---- A-3 NSFL 熔断 ----

def test_fuse_reject(srv):
    r = srv.handle_line(_j({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                            "params": {"name": "tdca:echo",
                                       "arguments": _echo_args("我们计划发币募资")}}))
    assert r["result"]["isError"] is True
    assert srv.fuse_log.is_file()  # 熔断日志已落
    assert "发币" in srv.fuse_log.read_text(encoding="utf-8")


def test_fuse_reject_also_stamped(srv, tmp_path):
    srv.handle_line(_j({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                        "params": {"name": "tdca:echo", "arguments": _echo_args("搞个代币")}}))
    doc = srv.wm.get("NCA-MCP-" + __import__("datetime").datetime.now(
        __import__("datetime").timezone.utc).strftime("%Y%m%d") + "-001")
    assert doc["Operation-Type"] == "FuseReject"


def test_fuse_negation_exempt(srv):
    r = srv.handle_line(_j({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                            "params": {"name": "tdca:echo",
                                       "arguments": _echo_args("我们承诺不发币、不代币化")}}))
    assert "isError" not in r["result"]


def test_precheck_unit(tmp_path):
    ok, hits = precheck({"text": "不发币"}, tmp_path / "f.log")
    assert ok and not hits and not (tmp_path / "f.log").exists()
    ok, hits = precheck({"text": "密谋公售"}, tmp_path / "f.log")
    assert not ok and "公售" in hits


# ---- A-4 存证可查 ----

def test_nca_get(srv):
    srv.handle_line(_j({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                        "params": {"name": "tdca:echo", "arguments": _echo_args("x")}}))
    nid = srv.wm.chain()[-1]["NCA-ID"]
    r = srv.handle_line(_j({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                            "params": {"name": "nca:get", "arguments": {"nca_id": nid}}}))
    assert nid in r["result"]["content"][0]["text"]


def test_nca_get_missing(srv):
    r = srv.handle_line(_j({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                            "params": {"name": "nca:get", "arguments": {"nca_id": "NOPE"}}}))
    assert "存证不存在" in r["result"]["content"][0]["text"]


def test_unknown_tool(srv):
    r = srv.handle_line(_j({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                            "params": {"name": "evil:tool", "arguments": {}}}))
    assert r["error"]["code"] == -32602


# ---- 模块 5 TDCA_CORE ----

def test_core_load():
    core = load_core()
    assert core["core_id"] == "TDCA_CORE"
    assert set(core["protocols"]) == {"TDCA-CONST", "NSFL-V0.2",
                                      "TDCA-WORKING-SPEC-001", "TDCA-OPC-COMMUNITY-001"}
    assert "不发币" in core["hard_rules"]


def test_core_tool(srv):
    r = srv.handle_line(_j({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                            "params": {"name": "tdca:core", "arguments": {}}}))
    assert "TDCA-CONST" in r["result"]["content"][0]["text"]
