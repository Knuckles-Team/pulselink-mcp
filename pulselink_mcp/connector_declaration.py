"""What Pulselink provides to the core (SCION-CONNECTOR-CONTROL-R075.9).

Declared in typed code; the served ``connector://resources`` is derived from it.
The ``PROFILE`` block is what the README and the connector page are rendered from.
"""

from __future__ import annotations

from scion_sdk.manifest.connector_declaration import (
    ConnectorDeclaration,
    DashboardCard,
)
from scion_sdk.manifest.connector_profile import (
    ConnectorProfile,
    ProfileExample,
    ProfilePurpose,
    ProfileSetting,
)

PROFILE = ConnectorProfile(
    sentence=(
        "Search, read, list and transcribe open-web, news, social, developer and media "
        "sources without keys, and optionally keep what you find in the knowledge graph."
    ),
    asks=(
        "What are people on Hacker News saying about this new database release?",
        "Get me the transcript of this YouTube talk so I can quote from it.",
        "Which of my sources are healthy and which ones are missing a login?",
    ),
    example=ProfileExample(
        tool="pulse_search",
        arguments={"source": "hackernews", "query": "vector databases", "limit": 5},
        text="Returns up to five matching Hacker News items with title, url and text; nothing is changed.",
    ),
    purposes=(
        ProfilePurpose(
            purpose="Search",
            can_do="Search one source and get normalized documents with a cursor to continue.",
            tools=("pulse_search",),
        ),
        ProfilePurpose(
            purpose="Read one item",
            can_do="Fetch the full text, body or transcript of one URL or source id.",
            tools=("pulse_fetch",),
        ),
        ProfilePurpose(
            purpose="List a channel",
            can_do="List the items of a subreddit, feed or other channel of a source.",
            tools=("pulse_list",),
        ),
        ProfilePurpose(
            purpose="Transcribe media",
            can_do="Turn a video or audio URL into text.",
            tools=("pulse_transcribe",),
        ),
        ProfilePurpose(
            purpose="Sources and health",
            can_do="List the registered sources and report each source's backend and credential health.",
            tools=("pulse_sources", "pulse_status"),
        ),
        ProfilePurpose(
            purpose="Knowledge graph",
            can_do="Search or list a source and write the documents into the knowledge graph.",
            tools=("pulse_ingest",),
        ),
    ),
    settings=(
        ProfileSetting(
            name="SOURCE_CREDENTIALS",
            required=False,
            meaning="JSON object mapping a source name to its credential descriptor, for sources that need a login.",
            example='{"reddit": {"type": "bearer", "secret": "env://REDDIT_TOKEN"}}',
        ),
        ProfileSetting(
            name="PULSELINK_BOOKMARK_ROOT",
            required=False,
            meaning="Directory of saved bookmarks to serve through the offline bookmark reader; unset means no reader.",
            example="/data/bookmarks",
        ),
    ),
)

DECLARATION = ConnectorDeclaration.provides_nothing(
    title="Pulselink",
    dashboard=DashboardCard(
        widget_type="pulselink",
        name="PulseLink",
        category="Data & Research",
        icon="radio",
        env_prefix="PULSELINK",
    ),
    profile=PROFILE,
)
