# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.3.11] - 2026-12-03

### Added
- Offline bookmark reader: the `bookmarks_read` tool is served when `PULSELINK_BOOKMARK_ROOT` names an authorized directory; unset skips registration (CONN-PULSELINK-MCP-CONNECTOR-CONTENT-R002).

## [2.3.10] - 2026-12-03

### Changed
- Require scion-sdk 0.14.1. The server starts under the SDK's served-security profile and its owner-approval check.

## [Unreleased]

### Changed
- Breaking: 6 tools of the previous release are no longer served (the pulselink_* tools derived from the client methods are served once, as pulse_*). They are listed under `[tool.pipelines] retired-tools` with their successors.

### Fixed
- `pulse_*` tools no longer report a bare "Operation failed" when KG ingest is unavailable: the search result is returned with an `ingest` error block, and other failures carry their `cause`.
- `pulse_*` tools no longer report a bare "Operation failed" when KG ingest is unavailable: the search result is returned with an `ingest` error block, and other failures carry their `cause`.

## [Unreleased]

### Added
- Hosted X (Twitter) search/browse tools (`integrations/x_search_tool.py`), externalized from agent-utilities, exposing keyless X reach over the source ladder.

## [2.3.7] - 2026-10-30

### Changed
- Require `scion-sdk>=0.6.4,<0.7.0`; `uv.lock` relocked.

## [2.3.5] - 2026-10-27

### Added
- Packaged `pulselink-mcp-development` skill documenting the connector's rapid-delivery, source-ladder, security, package, and release contracts.

## [0.1.0] - 2026-06-14

### Added
- Initial release.
- Modular subfolders for API wrappers (`api/`) and action-routed MCP tools (`mcp/`).
- Material-theme mkdocs documentation site (7 standard pages).
- Full pre-commit quality gate and flat `tests/` structure.
