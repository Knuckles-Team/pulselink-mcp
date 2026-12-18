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


#: Every tool the previous PyPI release served.
PREVIOUS_RELEASE_TOOLS = (
    "pulse_fetch",
    "pulse_ingest",
    "pulse_list",
    "pulse_search",
    "pulse_status",
    "pulse_transcribe",
    "pulselink_fetch",
    "pulselink_list_items",
    "pulselink_search",
    "pulselink_sources",
    "pulselink_status",
    "pulselink_transcribe",
)
#: The previous-release tools this release no longer serves, and the served tool that replaces each
#: (None: removed with no successor).
RETIRED_TOOLS = {
    "pulselink_search": "pulse_search",
    "pulselink_fetch": "pulse_fetch",
    "pulselink_list_items": "pulse_list",
    "pulselink_sources": "pulse_sources",
    "pulselink_status": "pulse_status",
    "pulselink_transcribe": "pulse_transcribe",
}


def test_retired_tool_names_point_to_their_successors() -> None:
    """Each lost name is declared retired, no longer served, and its successor is served."""
    from scion_sdk.connector_builder.check_tool_parity import (
        declared_retired_tools,
        lost_tools,
    )

    served = _served()
    retired = declared_retired_tools(Path(__file__).resolve().parents[1])
    assert set(RETIRED_TOOLS) <= retired
    assert not set(RETIRED_TOOLS) & served
    assert {new for new in RETIRED_TOOLS.values() if new} <= served
    # The previous release served every old name; with the declaration none is a lost tool,
    # and the declared names are exactly the lost ones.
    assert lost_tools(set(PREVIOUS_RELEASE_TOOLS), served, retired) == []
    assert lost_tools(set(PREVIOUS_RELEASE_TOOLS), served, set()) == sorted(
        RETIRED_TOOLS
    )
