import asyncio
import json

import pytest
from fastmcp import Client

from pulselink_mcp.mcp_server import (
    BOOKMARK_ROOT_ENV,
    BOOKMARK_VOCABULARY_REVISION,
    get_mcp_instance,
)


def _request(path: str) -> dict:
    return {
        "relative_path": path,
        "export_revision": "social-v1",
        "vocabulary_revision": BOOKMARK_VOCABULARY_REVISION,
    }


async def _call(mcp, path: str):
    async with Client(mcp) as client:
        names = {tool.name for tool in await client.list_tools()}
        if "bookmarks_read" not in names:
            return names, None
        result = await client.call_tool(
            "bookmarks_read", {"request": _request(path)}
        )
        return names, result


@pytest.mark.spec("CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R002")
def test_tool_reads_authorized_root_only(tmp_path, monkeypatch):
    root = tmp_path / "root"
    root.mkdir()
    (root / "marks.json").write_text(
        json.dumps([{"id": "b1", "text": "read #osint via https://example.org/a"}])
    )
    (tmp_path / "outside.json").write_text(json.dumps([{"id": "x", "text": "no"}]))
    monkeypatch.setenv(BOOKMARK_ROOT_ENV, str(root))
    mcp, _, _ = get_mcp_instance(command_args=[])

    _, inside = asyncio.run(_call(mcp, "marks.json"))
    assert inside.data.bookmarks[0].bookmark_id == "b1"

    with pytest.raises(Exception, match="access_denied"):
        asyncio.run(_call(mcp, "../outside.json"))


@pytest.mark.spec("CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R002")
def test_missing_root_skips_registration(monkeypatch):
    monkeypatch.delenv(BOOKMARK_ROOT_ENV, raising=False)
    mcp, _, _ = get_mcp_instance(command_args=[])
    names, result = asyncio.run(_call(mcp, "marks.json"))
    assert "bookmarks_read" not in names
    assert result is None
