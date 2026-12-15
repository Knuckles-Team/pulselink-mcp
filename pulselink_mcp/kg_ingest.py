"""Native medulla ingestion for PulseLink records.

Connector-specific mappers emit
canonical node_type nodes and relationship edges through the
``scion_sdk.ingest`` knowledge-ingest facade, which owns the transaction
and raises ``IngestError`` when the authoritative engine cannot commit.
"""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
from typing import Any

from scion_sdk.ingest import (
    ChangeSet,
    ContractSource,
    Entity,
    IngestError,
    KnowledgeIngest,
    Relationship,
    current_ingest,
)
from scion_sdk.links import (
    LINK_KEY_NODE_TYPE,
    LinkContractError,
    get_contract,
    key_node_id,
    normalize_key,
)

from pulselink_mcp.social_entities import (
    extract_structured_entities,
    to_kg_rows,
)

logger = logging.getLogger("pulselink_mcp.kg")

_SOURCE = "pulselink-mcp"
_DOMAIN = "pulselink"
#: The local declaration the engine must have accepted: the connector's mappings.
_DECLARATION = Path(__file__).parent / "ontology" / "mappings" / "source.yaml"

#: The contract every binding of this connector runs under; its digest is the
#: SHA-256 of the shipped mapping declaration, so a changed declaration is
#: refused (``contract_not_accepted``) until the engine accepts the new one.
CONTRACT = ContractSource(digest=hashlib.sha256(_DECLARATION.read_bytes()).hexdigest())

_BINDING = CONTRACT.bind(_SOURCE, _DOMAIN)

#: The citation-to-capture join: a search result is a reference, keyed by its result URL.
CITATION_CONTRACT = "source-citation-link"
CITATION_RELATIONSHIP = "citesCapture"


def _to_entity(record: dict[str, Any]) -> Entity:
    return Entity(
        id=record["id"],
        node_type=record["node_type"],
        properties={k: v for k, v in record.items() if k not in ("id", "node_type")},
    )


def _to_relationship(record: dict[str, Any]) -> Relationship:
    properties = {
        k: v for k, v in record.items() if k not in ("source", "target", "relationship")
    }
    return Relationship(
        source=record["source"],
        target=record["target"],
        relationship=record["relationship"],
        properties=properties or None,
    )


async def ingest_entities(
    entities: list[dict[str, Any]],
    relationships: list[dict[str, Any]] | None = None,
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Write canonical typed nodes and relationships in one change set."""
    if not entities:
        raise IngestError("ingest_entities needs at least one entity")
    change_set = ChangeSet(
        entities=tuple(_to_entity(e) for e in entities),
        relationships=tuple(_to_relationship(r) for r in relationships or ()),
    )
    service = ingest or current_ingest()
    receipt = await service.submit(_BINDING, change_set)
    return {"nodes": receipt.affected_count, "edges": receipt.relationship_count}


async def ingest_documents(
    documents: list[dict[str, Any]],
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Write searchable documents, typed canonically, through the ingest facade.

    A textless document is dropped; if none remain, raises ``IngestError``.
    """
    mapped = [d for d in documents if d.get("text")]
    if not mapped:
        raise IngestError("ingest_documents needs at least one document with text")
    entities = [{**d, "node_type": d.get("node_type", "Document")} for d in mapped]
    return await ingest_entities(entities, ingest=ingest)


def _present(value: Any) -> Any:
    """Pass a value through, or None if it's falsy (empty string/dict/etc.)."""
    return value or None


def _drop_none_values(d: dict[str, Any]) -> dict[str, Any]:
    """Filter out keys whose value is None, so absent fields aren't written."""
    return {k: v for k, v in d.items() if v is not None}


def _document_node(
    source: str, doc_id: str, ext: str, text: str, d: dict[str, Any]
) -> dict[str, Any]:
    """Build the :Document node payload for one mapped document."""
    metrics = d.get("metrics") or {}
    extra = d.get("extra") or {}
    node: dict[str, Any] = {
        "id": doc_id,
        "node_type": "Document",
        "title": _present(d.get("title")),
        "text": text,
        "source_uri": _present(d.get("url")),
        "permalink": _present(d.get("url")),
        "author": _present(d.get("author")),
        "created_at": _present(d.get("created_at")),
        "sourceKey": source,
        "backendName": _present(extra.get("backend")),
        "externalToolId": ext,
    }
    if metrics:
        node["engagement"] = json.dumps(metrics, ensure_ascii=False, sort_keys=True)
    return _drop_none_values(node)


def _document_entity_nodes(
    d: dict[str, Any], doc_id: str, seen_entities: set[str]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Free-first deterministic entity extraction (deterministic social entity mining):
    mine the platform's OWN structured entities.hashtags/user_mentions/urls
    (passed through by the social backends' ``extra["entities"]``) into
    :Hashtag/:Mention/:Tool nodes, before any LLM enrichment runs on this
    document. Zero-cost, deterministic, reproducible, auditable. Dedupes new
    node ids against ``seen_entities`` (shared across the whole mapping call).
    """
    raw_entities = (d.get("extra") or {}).get("entities")
    if not raw_entities:
        return [], []
    structured = extract_structured_entities({"entities": raw_entities})
    if structured.is_empty():
        return [], []
    extra_nodes, extra_edges = to_kg_rows(structured, document_id=doc_id)
    nodes = []
    for n in extra_nodes:
        if n["id"] not in seen_entities:
            seen_entities.add(n["id"])
            nodes.append(n)
    return nodes, extra_edges


def _author_contribution(
    doc_id: str, d: dict[str, Any], seen_people: set[str]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Build the :Person node (deduped against ``seen_people``) + :authoredBy link, if any."""
    author = (d.get("author") or "").strip()
    if not author:
        return [], []
    pid = f"pulselink:person:{author}"
    nodes: list[dict[str, Any]] = []
    if pid not in seen_people:
        seen_people.add(pid)
        nodes.append({"id": pid, "node_type": "Person", "name": author})
    relationships = [{"source": doc_id, "target": pid, "relationship": "authoredBy"}]
    return nodes, relationships


def _citation_contribution(
    source: str,
    ext: str,
    d: dict[str, Any],
    seen_entities: set[str],
    refused: list[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Build the :SearchResult node and its link to the shared citation key node.

    The key is the ``source-citation-link`` contract's normalization of the
    result URL. A document with no URL links nothing; a URL that is no key
    refuses that one edge (the id is appended to ``refused``) and the result node
    is still written.
    """
    url = _present(d.get("url"))
    if url is None:
        return [], []
    result_id = f"pulselink:result:{source}:{ext}"
    nodes = [
        {
            "id": result_id,
            "node_type": "SearchResult",
            "url": url,
            "title": _present(d.get("title")),
            "sourceKey": source,
        }
    ]
    contract = get_contract(CITATION_CONTRACT)
    try:
        key = normalize_key(contract, url)
    except LinkContractError as exc:
        logger.warning("pulse link key refused for %s: %s", result_id, exc.code)
        refused.append(result_id)
        return [_drop_none_values(nodes[0])], []
    node_id = key_node_id(contract, key)
    if node_id not in seen_entities:
        seen_entities.add(node_id)
        nodes.append(
            {
                "id": node_id,
                "node_type": LINK_KEY_NODE_TYPE,
                "contract": contract.name,
                "key": key,
            }
        )
    relationships = [
        {"source": result_id, "target": node_id, "relationship": CITATION_RELATIONSHIP}
    ]
    return [_drop_none_values(n) for n in nodes], relationships


def _map_one_document(
    source: str,
    src_id: str,
    d: dict[str, Any],
    seen_people: set[str],
    seen_entities: set[str],
    refused: list[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Map one PulseDocument dict → (nodes, relationships); ([], []) to skip it."""
    ext = str(d.get("id") or "").strip()
    if not ext:
        return [], []
    text = d.get("text") or d.get("title")
    if not text:
        return [], []
    doc_id = f"pulselink:document:{source}:{ext}"

    nodes = [_document_node(source, doc_id, ext, text, d)]
    relationships = [{"source": doc_id, "target": src_id, "relationship": "fromSource"}]

    entity_nodes, entity_edges = _document_entity_nodes(d, doc_id, seen_entities)
    nodes.extend(entity_nodes)
    relationships.extend(entity_edges)

    author_nodes, author_edges = _author_contribution(doc_id, d, seen_people)
    nodes.extend(author_nodes)
    relationships.extend(author_edges)

    result_nodes, result_edges = _citation_contribution(
        source, ext, d, seen_entities, refused
    )
    nodes.extend(result_nodes)
    relationships.extend(result_edges)

    return nodes, relationships


def _map_documents(
    source: str, documents: list[dict[str, Any]], refused: list[str] | None = None
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Map PulseDocument dicts → (typed entity nodes, relationships).

    Emits one :PulseSource node for ``source`` plus, per document, a :Document node (text +
    provenance, linked ``:fromSource``) and — when an author is present — a :Person node
    (linked ``:authoredBy``). :Document nodes keep their type so hub-side enrichment
    chunks/embeds them.
    """
    src_id = f"pulselink:source:{source}"
    nodes: list[dict[str, Any]] = [
        {"id": src_id, "node_type": "PulseSource", "name": source, "sourceKey": source}
    ]
    relationships: list[dict[str, Any]] = []
    seen_people: set[str] = set()
    seen_entities: set[str] = set()
    refusals: list[str] = [] if refused is None else refused

    for d in documents or []:
        doc_nodes, doc_relationships = _map_one_document(
            source, src_id, d, seen_people, seen_entities, refusals
        )
        nodes.extend(doc_nodes)
        relationships.extend(doc_relationships)

    return nodes, relationships


async def ingest_pulse_documents(
    source: str,
    documents: list[dict[str, Any]],
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Map PulseLink result documents → :Document/:PulseSource/:Person nodes and ingest.

    ``documents`` is the ``documents`` list of a ``pulse_search``/``pulse_list`` result
    (or a single fetched doc wrapped in a list).
    """
    refused: list[str] = []
    nodes, relationships = _map_documents(source, documents, refused)
    # Only the lone :PulseSource node means nothing usable was mapped.
    if len(nodes) <= 1:
        raise IngestError("PulseLink ingest requires at least one document")
    written = await ingest_entities(nodes, relationships, ingest=ingest)
    return {**written, "link_refusals": len(refused)}
