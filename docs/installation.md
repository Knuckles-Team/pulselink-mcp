# Installation

`pulselink-mcp` is a standard Python package and a prebuilt container image.

## Requirements

- **Python 3.11 – 3.14**.
- A reachable target service instance and access token.

## From PyPI (recommended)

```bash
pip install pulselink-mcp
```

### Optional extras

| Extra | Install | Pulls in |
|---|---|---|
| `mcp` | `pip install "pulselink-mcp[mcp]"` | FastMCP MCP-server runtime (`scion-sdk`) |
| `youtube` | `pip install "pulselink-mcp[youtube]"` | `yt-dlp`, for the `youtube` source |
| `audio` | `pip install "pulselink-mcp[audio]"` | `faster-whisper`, for transcribing audio |
| `sources` | `pip install "pulselink-mcp[sources]"` | `youtube` and `feeds` |
| `all` | `pip install "pulselink-mcp[all]"` | Everything above |

The source extras are imported lazily; the keyless web, forum, news and developer
sources work without them. (`feeds` is kept for compatibility: `feedparser` is a
core dependency.)

## From source

```bash
git clone https://github.com/Knuckles-Team/pulselink-mcp.git
cd pulselink-mcp
pip install -e ".[all]"
```

## Docker

```bash
docker pull example/pulselink-mcp@sha256:<digest>
```
