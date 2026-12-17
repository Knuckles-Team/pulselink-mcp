# Pulselink

[Pages](https://knuckles-team.github.io/pulselink-mcp/) | [Canopy](https://knuckles-team.github.io/architecture/#repo=pulselink-mcp) | [Organization](https://knuckles-team.github.io/)

[![PyPI](https://img.shields.io/pypi/v/pulselink-mcp)](https://pypi.org/project/pulselink-mcp/) [![License](https://img.shields.io/pypi/l/pulselink-mcp)](LICENSE) [![CI](https://github.com/Knuckles-Team/pulselink-mcp/actions/workflows/connector.yml/badge.svg)](https://github.com/Knuckles-Team/pulselink-mcp/actions/workflows/connector.yml)

Search, read, list and transcribe open-web, news, social, developer and media sources without keys, and optionally keep what you find in the knowledge graph.

## What you can ask

- What are people on Hacker News saying about this new database release?
- Get me the transcript of this YouTube talk so I can quote from it.
- Which of my sources are healthy and which ones are missing a login?

## Use it through Arbora

```bash
arbora plugin install --harness <harness>
```

`<harness>` is one of `claude-code`, `opencode`, `codex`, `grok`. Then ask your harness to find the tools: `find(intent="Pulselink tools")`. Arbora serves this connector as the fleet server `pulselink-mcp`.

If `find` does not list the tools, the connector is not enabled in your Arbora yet. Ask the operator of your Arbora to enable `pulselink-mcp`, or start it yourself as below.

Without Arbora, install the package and start the server yourself:

```bash
pip install pulselink-mcp
pulselink-mcp --transport stdio
```

## Example

Returns up to five matching Hacker News items with title, url and text; nothing is changed.

```python
act(
    op="fleet.call",
    params={
        "server": "pulselink-mcp",
        "tool": "pulse_search",
        "arguments": {"source": "hackernews", "query": "vector databases", "limit": 5},
    },
)
```

## Tools by purpose

7 tools; 6 only read and change nothing. The last column names every tool that changes or removes data.

| Purpose | What you can do | Tools that change or remove data |
|---|---|---|
| Search | Search one source and get normalized documents with a cursor to continue. | none |
| Read one item | Fetch the full text, body or transcript of one URL or source id. | none |
| List a channel | List the items of a subreddit, feed or other channel of a source. | none |
| Transcribe media | Turn a video or audio URL into text. | none |
| Sources and health | List the registered sources and report each source's backend and credential health. | none |
| Knowledge graph | Search or list a source and write the documents into the knowledge graph. | `pulse_ingest` |

## Settings

| Setting | Required | What it does |
|---|---|---|
| `SOURCE_CREDENTIALS` | no | JSON object mapping a source name to its credential descriptor, for sources that need a login. |
| `PULSELINK_BOOKMARK_ROOT` | no | Directory of saved bookmarks to serve through the offline bookmark reader; unset means no reader. |

Transport, port, TLS profile and telemetry settings that every connector shares come from the SDK (`SCION_*` and `MCP_*`; see the scion-sdk documentation). Secrets are never written to logs.

## Development

```bash
scripts/bootstrap.sh
uv run pytest
```

Architecture and the full environment-variable reference are in [`docs/`](docs/).

## License

MIT. See [LICENSE](LICENSE).
