# Configuration, trust, and privacy

This page is the operator contract for `pulselink-mcp`. Package-specific endpoint,
authentication, tool-toggle, and model settings remain documented in the
repository README and the installed command's `--help` output. Runtime values
must be injected by the launcher; they do not belong in source, packaged skill
content, traces, or generated reports.

## Capability configuration

The current capability surface is defined by three versioned artifacts:

- the action-routed MCP tools described in the README and `docs/usage.md`;
- the compact canonical skill plus any specialist `WORKFLOW.md` procedures;
- `connector_manifest.yml` and its ontology, mappings, shapes, fixtures,
  migrations, tool-schema fingerprints, and certification metadata.

Treat those artifacts as a unit during release and deployment. Do not enable a
skill whose certification or tool-schema fingerprint does not match the
installed package. Use the compact/intent-oriented tool surface for delegated
agents; expose verbose per-operation tools only for explicit operator diagnostics.

## Runtime values and secrets

- Provide service endpoints, tenant identifiers, credentials, and model keys
  through environment variables or a mounted secret provider.
- Use non-personal agent aliases and opaque tenant/correlation identifiers.
- Keep developer directories, workstation names, and deployment hostnames out
  of checked-in configuration.
- Bind network transports to an explicitly chosen interface and require the
  deployment's MCP authentication policy before accepting remote traffic.
- Enable optional agent, embedding, evolution, or observability features only
  when their dependencies and backends are configured and healthy.

The checked-in examples use `localhost` for loopback-only development and
`example.invalid` for replaceable network endpoints. Neither value is a
production default.

## TLS trust

Certificate and hostname verification are required. Outbound clients resolve a
named transport-security profile through `AgentConfig`. Select it with
`TLS_PROFILE`; provide the runtime-only profile catalog through
`TLS_PROFILES_REF` (preferred) or `TLS_PROFILES`. A profile may use platform
trust, a complete-chain PEM bundle, mTLS material, and a proxy without reducing
the policy to a Boolean. `SSL_CERT_FILE` and `REQUESTS_CA_BUNDLE` remain standard
runtime inputs when no named profile is selected. Set `UV_NATIVE_TLS=true` only
for the separate `uvx` package-fetch transport when platform trust is required.

Do not disable verification to work around an incomplete server chain. Keep CA
bundle locations environment-configured and stable for the runtime; never embed
a workstation path or certificate material in MCP configuration.

## Privacy and data governance

The default observability posture is metadata-only. Do not persist prompts,
message bodies, tool inputs/results, document content, raw traces, credentials,
local paths, hostnames, or personal identity unless an approved data contract
explicitly requires it. Keep Langfuse or OTLP content capture disabled unless a
reviewed retention and access policy authorizes it.

When connector ingestion is enabled, each change must carry tenant, ACL,
classification, retention, provenance, and checkpoint/delta metadata. Reject or
quarantine records that cannot satisfy that contract; never silently widen a
tenant scope. Logs and reports should contain counts, status, and opaque
references only.

## Deployment verification

1. Validate the capability bundle and skill metadata against the installed tool
   schemas.
2. Confirm required secrets are present without printing their values.
3. Check the complete TLS chain with certificate verification enabled.
4. Exercise health/readiness and one least-privilege read operation.
5. Confirm traces arrive under the expected opaque tenant/run identifiers and
   contain no captured content.
6. Record only sanitized pass/fail evidence and version identifiers.

## Source credentials

Keyless sources (`youtube`, `web`, `rss`, `news`, `hackernews`, `v2ex`, `bilibili`)
need no configuration. Sources with a higher-fidelity authenticated backend
(`x`, `reddit`, `github`, `linkedin`, `exa`) use it when a credential is set and
otherwise fall back to the public or cookie backend. `pulse_status` reports each
source's backend and credential health.

`SOURCE_CREDENTIALS` is a JSON object mapping a source name to a descriptor.
Every secret is a reference (`env://NAME` or `openbao://mount/path#field`),
resolved on each use through the SDK credential provider and never retained,
logged or echoed. Descriptor types:

| `type` | Fields |
|---|---|
| `api_key` | `secret`; optional `prefix` (prepended to the value), `header` (default `Authorization`) or `param` (send as a query parameter instead) |
| `bearer` | `secret`; sent as `Authorization: Bearer ...` |
| `cookie_session` | `secret` holds a `name=value; name2=value2` cookie string |
| `oauth2` | client-credentials flow: `token_url`, `client_id`, `client_secret_secret` |

```json
{
  "github": {"type": "api_key", "secret": "env://GITHUB_TOKEN", "prefix": "token "},
  "reddit": {"type": "bearer", "secret": "env://REDDIT_TOKEN"}
}
```

## Offline bookmark reader

Set `PULSELINK_BOOKMARK_ROOT` to the directory of saved bookmarks to serve. There
is no default: when it is unset or blank, the reader is not registered.
