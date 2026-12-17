"""PulseLink MCP tools — keyless open-web/social research reach.

CONCEPT:PK-OS.governance.search-fetch-list-transcribe — search/fetch/list/transcribe across every source ladder, plus
a server-side ``pulse_status`` doctor reporting per-source backend + credential
health. Each tool drives the :class:`~pulselink_mcp.api.PulseLinkClient` (over the
source registry); the blocking HTTP/yt-dlp work runs in a worker thread so the
server stays async.
"""

from __future__ import annotations

import asyncio
import logging

from fastmcp import Context, FastMCP
from pydantic import Field

from ..api import PulseLinkClient
from ..sources import SOURCE_NAMES
from ..sources.base import CredentialAuthorityUnavailable

logger = logging.getLogger("pulselink_mcp.mcp")


async def _maybe_ingest(source: str, result: dict) -> dict:
    """Push a result's documents into the KG; never lose the result to an ingest failure.

    Returns ``result`` unchanged when ingest is skipped or succeeds, else ``result``
    plus an ``ingest`` block carrying the failure cause (ingest is a side effect of a
    search, not its success condition).
    """
    if not isinstance(result, dict) or result.get("error"):
        return result
    docs = result.get("documents")
    if docs is None and result.get("id"):  # a single fetched document
        docs = [result]
    if not docs:
        return result
    from ..kg_ingest import ingest_pulse_documents

    try:
        await ingest_pulse_documents(source, docs)
    except Exception as exc:  # reported to the caller below
        logger.warning("pulse ingest failed for %s: %s", source, exc)
        return {**result, "ingest": {"ingested": None, "error": str(exc)}}
    return result


def register_pulse_tools(mcp: FastMCP, client: PulseLinkClient) -> None:
    """Register pulse tools with one explicitly composed client."""
    if client is None:
        raise RuntimeError("pulse tools require an injected client")

    @mcp.tool(tags={"pulse"})
    async def pulse_search(
        source: str = Field(
            description=f"Source to search. One of: {', '.join(SOURCE_NAMES)}."
        ),
        query: str = Field(description="Search query."),
        cursor: str | None = Field(
            default=None, description="Opaque pagination cursor from a prior call."
        ),
        limit: int = Field(default=10, description="Max results to return."),
        ctx: Context | None = None,
    ) -> dict:
        """Search a source and return normalized documents. CONCEPT:PK-OS.governance.search-fetch-list-transcribe"""
        if ctx:
            await ctx.info("Executing configured pulse search")
        try:
            result = await asyncio.to_thread(
                client.search, source, query, cursor, limit
            )
            return await _maybe_ingest(source, result)
        except CredentialAuthorityUnavailable:
            raise
        except Exception as exc:  # surface as a tool error, not a crash
            logger.exception("pulse operation failed for %s", source)
            return {"error": "Operation failed", "source": source, "cause": str(exc)}

    @mcp.tool(tags={"pulse"})
    async def pulse_fetch(
        source: str = Field(description="Source the target belongs to."),
        target: str = Field(description="URL or source-native id to fetch in full."),
        ctx: Context | None = None,
    ) -> dict:
        """Fetch one item (full text/body/transcript). CONCEPT:PK-OS.governance.search-fetch-list-transcribe"""
        if ctx:
            await ctx.info(f"pulse_fetch source={source!r} target={target!r}")
        try:
            result = await asyncio.to_thread(client.fetch, source, target)
            return await _maybe_ingest(source, result)
        except CredentialAuthorityUnavailable:
            raise
        except Exception as exc:
            logger.exception("pulse operation failed for %s", source)
            return {"error": "Operation failed", "source": source, "cause": str(exc)}

    @mcp.tool(tags={"pulse"})
    async def pulse_list(
        source: str = Field(description="Source to list from."),
        channel: str = Field(
            description="Channel/feed/subreddit/node within the source "
            "(e.g. a subreddit, an RSS feed URL, a V2EX node)."
        ),
        cursor: str | None = Field(default=None, description="Pagination cursor."),
        limit: int = Field(default=10, description="Max items to return."),
        ctx: Context | None = None,
    ) -> dict:
        """List items from a source channel/feed. CONCEPT:PK-OS.governance.search-fetch-list-transcribe"""
        if ctx:
            await ctx.info(f"pulse_list source={source!r} channel={channel!r}")
        try:
            result = await asyncio.to_thread(
                client.list_items, source, channel, cursor, limit
            )
            return await _maybe_ingest(source, result)
        except CredentialAuthorityUnavailable:
            raise
        except Exception as exc:
            logger.exception("pulse operation failed for %s", source)
            return {"error": "Operation failed", "source": source, "cause": str(exc)}

    @mcp.tool(tags={"pulse"})
    async def pulse_transcribe(
        target: str = Field(description="Video/audio URL or id to transcribe."),
        source: str = Field(
            default="youtube",
            description="Source providing the media (default 'youtube').",
        ),
        ctx: Context | None = None,
    ) -> dict:
        """Transcribe video/audio to text. CONCEPT:PK-OS.governance.audio-video-sources-transcript"""
        if ctx:
            await ctx.info(f"pulse_transcribe source={source!r} target={target!r}")
        try:
            return await asyncio.to_thread(client.transcribe, target, source)
        except CredentialAuthorityUnavailable:
            raise
        except Exception as exc:
            logger.exception("pulse operation failed for %s", source)
            return {"error": "Operation failed", "source": source, "cause": str(exc)}

    @mcp.tool(tags={"pulse"})
    async def pulse_sources(ctx: Context | None = None) -> dict:
        """List the names of the registered sources. CONCEPT:PK-OS.governance.search-fetch-list-transcribe"""
        if ctx:
            await ctx.info("pulse_sources")
        return {"sources": await asyncio.to_thread(client.sources)}

    @mcp.tool(tags={"pulse"})
    async def pulse_status(ctx: Context | None = None) -> dict:
        """Per-source backend + credential health (the doctor). CONCEPT:PK-OS.governance.search-fetch-list-transcribe"""
        if ctx:
            await ctx.info("pulse_status")
        return await asyncio.to_thread(client.status)

    @mcp.tool(tags={"pulse", "kg"})
    async def pulse_ingest(
        source: str = Field(description="Source to pull from (see pulse_search)."),
        query: str = Field(
            default="", description="Search query (used when no channel is given)."
        ),
        channel: str = Field(
            default="",
            description="Channel/feed/subreddit/node to list from instead of searching.",
        ),
        limit: int = Field(default=10, description="Max documents to pull + ingest."),
        ctx: Context | None = None,
    ) -> dict:
        """Search/list a source and natively ingest the results into medulla.

        Lists via the real PulseLink client (``pulse_list`` when ``channel`` is set,
        else ``pulse_search``) and pushes the documents as typed :Document nodes linked to
        their :PulseSource and :Person author. Native-ingest failures propagate to the
        caller. CONCEPT:AU-KG.ingest.enterprise-source-extractor
        """
        if ctx:
            await ctx.info(
                f"pulse_ingest source={source!r} channel={channel!r} query={query!r}"
            )
        try:
            if channel:
                result = await asyncio.to_thread(
                    client.list_items, source, channel, None, limit
                )
            else:
                result = await asyncio.to_thread(
                    client.search, source, query, None, limit
                )
        except CredentialAuthorityUnavailable:
            raise
        except Exception as exc:
            logger.exception("pulse operation failed for %s", source)
            return {"error": "Operation failed", "source": source, "cause": str(exc)}

        docs = result.get("documents", [])
        from ..kg_ingest import ingest_pulse_documents

        ingested = await ingest_pulse_documents(source, docs)
        return {"source": source, "listed": len(docs), "ingested": ingested}
