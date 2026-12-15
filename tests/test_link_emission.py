"""A search result joins the shared citation key as a reference (CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R006)."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest
from scion_sdk.links import (
    declaration_problem,
    get_contract,
    key_node_id,
    normalize_key,
)

from pulselink_mcp import kg_ingest

CONTRACT = get_contract("source-citation-link")


class _Ingest:
    def __init__(self) -> None:
        self.changes: Any = None

    async def submit(self, binding: Any, changes: Any) -> Any:
        self.changes = changes
        return SimpleNamespace(
            affected_count=len(changes.entities),
            relationship_count=len(changes.relationships),
        )


def _doc(doc_id: str, url: str | None) -> dict[str, Any]:
    return {
        "id": doc_id,
        "title": f"title {doc_id}",
        "text": f"text {doc_id}",
        "url": url,
    }


def _ingest(docs: list[dict[str, Any]]) -> tuple[dict[str, int], Any]:
    fake = _Ingest()
    result = asyncio.run(kg_ingest.ingest_pulse_documents("web", docs, ingest=fake))
    return result, fake.changes


@pytest.mark.spec("CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R006")
def test_the_search_result_is_a_reference_of_the_contract() -> None:
    assert (
        declaration_problem(
            kg_ingest.CITATION_CONTRACT,
            "reference",
            "SearchResult",
            kg_ingest.CITATION_RELATIONSHIP,
        )
        is None
    )


@pytest.mark.spec("CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R006")
def test_a_result_cites_the_normalized_capture_key() -> None:
    result, changes = _ingest(
        [
            _doc("a", "HTTPS://Example.COM:443/Post/?utm_source=x#top"),
            _doc("b", "https://example.com/Post"),
            _doc("c", None),
        ]
    )
    node = key_node_id(CONTRACT, normalize_key(CONTRACT, "https://example.com/Post"))
    assert result["link_refusals"] == 0
    keys = [e for e in changes.entities if e.node_type == "LinkKey"]
    assert [e.id for e in keys] == [node]
    assert keys[0].properties["contract"] == "source-citation-link"
    cites = {
        (r.source, r.target)
        for r in changes.relationships
        if r.relationship == "citesCapture"
    }
    assert cites == {
        ("pulselink:result:web:a", node),
        ("pulselink:result:web:b", node),
    }
    results = {e.id for e in changes.entities if e.node_type == "SearchResult"}
    assert results == {"pulselink:result:web:a", "pulselink:result:web:b"}


@pytest.mark.spec("CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R006")
def test_an_unusable_url_refuses_one_edge_not_the_run() -> None:
    result, changes = _ingest(
        [_doc("a", "https://example.com/a"), _doc("b", "not a url")]
    )
    assert result["link_refusals"] == 1
    assert {e.id for e in changes.entities if e.node_type == "Document"} == {
        "pulselink:document:web:a",
        "pulselink:document:web:b",
    }
    assert {
        r.source for r in changes.relationships if r.relationship == "citesCapture"
    } == {"pulselink:result:web:a"}
    assert "pulselink:result:web:b" in {
        e.id for e in changes.entities if e.node_type == "SearchResult"
    }
