"""CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R012: the source tools are served once, as the pulse_* tools."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from pulselink_mcp.connector_contracts import EFFECTS
from pulselink_mcp.mcp_server import get_mcp_instance

pytestmark = pytest.mark.spec("CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R012")

SECOND_GENERATION = (
    "pulselink_search",
    "pulselink_fetch",
    "pulselink_list_items",
    "pulselink_transcribe",
    "pulselink_status",
    "pulselink_sources",
)
SURVIVORS = {
    "pulse_sources",
    "pulse_search",
    "pulse_fetch",
    "pulse_list",
    "pulse_transcribe",
    "pulse_status",
    "pulse_ingest",
}
PACKAGE = Path(__file__).resolve().parents[1] / "pulselink_mcp"


@pytest.fixture(autouse=True)
def _server_argv(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.argv", ["pulselink-mcp"])


def _served() -> set[str]:
    server, _args, _middlewares = get_mcp_instance()
    return {tool.name for tool in asyncio.run(server.list_tools())}


def test_the_second_generation_tools_are_not_served() -> None:
    served = _served()
    assert not served & set(SECOND_GENERATION)
    assert SURVIVORS <= served


def test_no_prompt_or_contract_names_a_second_generation_tool() -> None:
    text = (PACKAGE / "connector_contracts.py").read_text(encoding="utf-8")
    for prompt in sorted((PACKAGE / "prompts").glob("*.json")):
        text += json.dumps(json.loads(prompt.read_text(encoding="utf-8")))
    assert [name for name in SECOND_GENERATION if f'"{name}"' in text] == []


def test_every_hand_written_tool_declares_its_effect() -> None:
    assert set(EFFECTS) == SURVIVORS
    assert EFFECTS["pulse_ingest"] == "write"
