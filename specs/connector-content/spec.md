# CONN-PULSELINK-MCP-CONNECTOR-CONTENT — The connector serves its packaged content

Owner: pulselink-mcp. Cross-repo IDs: `SCION-CONNECTOR-CONTROL-R071`, `SCION-CONNECTOR-CONTROL-R073`.

## Purpose and user stories

The `pulselink-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

## Delivery mapping

Component: pulselink-mcp connector
Part: conn.knowledge.pulselink-mcp — pulselink-mcp

Code: ../../pulselink_mcp/__init__.py

## Why a new spec

Searched `specs/` of `pulselink-mcp` with `git grep` for the terms of this spec. No other spec of this repository owns the capability, so this spec owns it.

## User Scenarios & Testing

### User Story 1 - Default content (Priority: P1)

The fleet operator and the engine rely on this behaviour of `pulselink-mcp`: `pyproject.toml` declares `pulselink-mcp` as the single `scion_sdk.connector` entry point. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `pulselink-mcp` connector built from the default branch, **When** `tests/test_default_content_surfaces.py::test_default_content_surfaces` runs, **Then** `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt.

### User Story 2 - Register the offline bookmark reader (Priority: P1)

The fleet operator and the engine rely on this behaviour of `pulselink-mcp`: Subsystem: connector. It is proven independently of the other stories.

**Acceptance Scenarios**:

1. **Given** the `pulselink-mcp` connector built from the default branch, **When** `tests/test_bookmark_tool_served.py::test_tool_reads_authorized_root_only` runs, **Then** test: `tests/test_bookmark_tool_served.py::test_tool_reads_authorized_root_only` (L3) calls the tool for a file inside and a path outside the root.

### Edge Cases

- The vendor service is unreachable or rejects the credential: the connector returns the SDK typed error and never a partial result.
- An argument outside the documented inputs is refused with the SDK typed refusal and causes no effect on the vendor service.

## Requirements

- **FR-001**: Default content. Rows: `CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R001`.
- **FR-002**: Register the offline bookmark reader. Rows: `CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R002`.
- **FR-003**: The packaged ontology extends only the core ontology and redeclares no core term (`CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R003`).

## Success Criteria

- **SC-001**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R001`.
- **SC-002**: Test: `tests/test_bookmark_tool_served.py::test_tool_reads_authorized_root_only` (L3) calls the tool for a file inside and a path outside the root. Rows: `CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R002`.

## Assumptions

- The `pulselink-mcp` package keeps the entry point and module layout named in the rows.
- The shared SDK supplies the transport, authentication, retry and certification helpers the rows reuse.

## Cross-connector use cases

The search result classes join with the classes other fleet connectors serve through the shared key of the `source-citation-link` contract.

### CQ-1 Which captured page does a search result or a citation point at?

- Join keys: web-search connectors (lucerna-mcp, pulselink-mcp) serve SearchResult, webarchiver serves WebCapture, archivebox-api serves WebSnapshot
- OWL: SearchResult citesCapture LinkKey; WebCapture hasLinkKey LinkKey; core:citesCapture is derived over the shared key node
- SHACL: every capture with a URL carries exactly one hasLinkKey whose key matches url:<64 hex digits>
- UQL: SELECT ?r ?c WHERE { ?r core:citesCapture ?c . ?c a core:WebCapture }

### CQ-2 Is a page that a genealogy source cites already captured?

- Join keys: gramps-mcp serves Source, webarchiver serves WebCapture, archivebox-api serves WebSnapshot
- OWL: Source citesCapture LinkKey; WebSnapshot hasLinkKey LinkKey
- SHACL: a cited URL names at most one key node; the node carries the contract and key properties
- UQL: SELECT ?s ?c WHERE { ?s core:citesCapture ?c }

### CQ-3 Which pages are held by more than one capture connector?

- Join keys: webarchiver serves RenderedWebPage, archivebox-api serves WebSnapshot, lucerna-mcp serves SearchResult
- OWL: WebSnapshot hasLinkKey LinkKey; RenderedWebPage hasLinkKey LinkKey
- SHACL: both anchors reach the same linkkey node id for one canonical URL
- UQL: SELECT ?a ?b WHERE { ?a core:hasLinkKey ?k . ?b core:hasLinkKey ?k . FILTER(?a != ?b) }

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R001` | plan.md Production caller chain | T-001 | tests/test_default_content_surfaces.py::test_default_content_surfaces |
| FR-002 | `CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R002` | plan.md Production caller chain | T-002 | tests/test_bookmark_tool_served.py::test_tool_reads_authorized_root_only |
| FR-003 | `CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R003` | plan.md Production caller chain | T-003 | tests/test_ontology_extends_core.py::test_pack_declares_no_core_term |

Cross-repo ID: PIPE-PAGES-R071 (pipelines' video hosting rule — the release-asset publication of CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R008; it resolves against pipelines' main when its hosting PR merges).
