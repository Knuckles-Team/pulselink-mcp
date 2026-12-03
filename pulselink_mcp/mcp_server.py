#!/usr/bin/python
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

from scion_sdk.adapters.bookmark_source import BookmarkReader, register_bookmark_tool
from scion_sdk.config import load_config
from scion_sdk.connector_identity import (
    connector_version as _connector_version,
)
from scion_sdk.mcp.content import ConnectorContent
from scion_sdk.mcp.server import create_mcp_server
from scion_sdk.mcp.tool_surface import register_tool_surface

from pulselink_mcp.api import PulseLinkClient
from pulselink_mcp.auth import create_client
from pulselink_mcp.sources.contracts import UnavailableCredentialAuthority

from .mcp import register_pulse_tools

if TYPE_CHECKING:
    from scion_sdk.credentials.resolver import CredentialResolver

__version__ = _connector_version("pulselink_mcp")

logger = logging.getLogger("MCP_Server")
logger.setLevel(logging.INFO)

BOOKMARK_ROOT_ENV = "PULSELINK_BOOKMARK_ROOT"
BOOKMARK_VOCABULARY_REVISION = "pulselink-v1"


def _build_mcp(
    client: PulseLinkClient, *, command_args: list[str] | None = None
) -> tuple[Any, Any, Any]:
    """Register one already-composed client on a new MCP surface."""
    load_config()
    args, mcp, middlewares = create_mcp_server(
        name="PulseLink MCP",
        version=__version__,
        command_args=command_args,
        content=ConnectorContent.for_package(
            "pulselink_mcp", Path(__file__).parent, __version__
        ),
        instructions=(
            "PulseLink — keyless open-web & social research reach. Search, fetch, "
            "list, and transcribe across YouTube, Reddit, X, Hacker News, the web, "
            "RSS/news, GitHub and more; pulse_status reports per-source health."
        ),
    )

    register_server_surface(mcp, client)
    register_bookmark_reader(mcp)

    for mw in middlewares:
        mcp.add_middleware(mw)

    return mcp, args, middlewares


def register_server_surface(mcp: Any, client: PulseLinkClient) -> None:
    """Register the original tools against the explicitly composed client."""
    register_tool_surface(
        mcp,
        client_cls=PulseLinkClient,
        get_client=lambda: client,
        service="pulselink-mcp",
        registrars=[
            ("pulse", "PULSETOOL", lambda target: register_pulse_tools(target, client))
        ],
    )


def register_bookmark_reader(mcp: Any, root: str | None = None) -> bool:
    """Serve the offline bookmark reader over the one authorized directory.

    ``PULSELINK_BOOKMARK_ROOT`` names that directory. There is no default: a
    missing key skips registration. Refusals are the SDK reader's typed codes.
    """
    configured = root if root is not None else os.environ.get(BOOKMARK_ROOT_ENV, "")
    if not configured.strip():
        return False
    reader = BookmarkReader(
        Path(configured),
        vocabulary_revision=BOOKMARK_VOCABULARY_REVISION,
        domains={},
    )
    register_bookmark_tool(mcp, reader)
    return True


def get_mcp_instance(*, command_args: list[str] | None = None) -> tuple[Any, Any, Any]:
    """Build the non-executable schema surface used by fleet introspection."""
    client = PulseLinkClient(
        UnavailableCredentialAuthority(),
    )
    return _build_mcp(client, command_args=command_args)


def get_runtime_mcp_instance(
    *,
    credential_resolver: CredentialResolver,
    command_args: list[str] | None = None,
) -> tuple[Any, Any, Any]:
    """Build an executable surface from an explicit credential resolver."""
    return _build_mcp(create_client(credential_resolver), command_args=command_args)


def mcp_server():
    if any(argument in {"-h", "--help"} for argument in sys.argv[1:]):
        get_mcp_instance()
        return

    from scion_sdk.credentials.resolution import (
        default_credential_resolver,
    )

    mcp, args, _ = get_runtime_mcp_instance(
        credential_resolver=default_credential_resolver()
    )

    print(f"PulseLink MCP v{__version__}", file=sys.stderr)
    print("\nStarting MCP Server", file=sys.stderr)
    print(f"  Transport: {args.transport.upper()}", file=sys.stderr)

    if args.transport == "stdio":
        mcp.run(transport="stdio")
    elif args.transport == "streamable-http":
        mcp.run(transport="streamable-http", host=args.host, port=args.port)
    elif args.transport == "sse":
        mcp.run(transport="sse", host=args.host, port=args.port)
    else:
        logger.error(f"Invalid transport: {args.transport}")
        sys.exit(1)


if __name__ == "__main__":
    mcp_server()
