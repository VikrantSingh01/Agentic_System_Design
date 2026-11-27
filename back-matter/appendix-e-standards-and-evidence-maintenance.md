# Appendix E: Standards, Compatibility, and Evidence Maintenance

> Editorial verification date: 2026-11-27
> Scope: maintaining the book's claims and a deployment's compatibility evidence.
> This appendix is a method, not a declaration that every product or source was reverified.

## What remains stable, and what must be refreshed

An agent architecture can outlive its current model, SDK, and protocol revision.
That does not make every implementation detail timeless. Preserve the design invariants
while testing changes to the parts that implement them.

| Evidence class | Example | Reader's interpretation | Maintenance action |
|---|---|---|---|
| Durable principle | Separate model proposals from enforced authority. | A design rule to apply and test. | Revisit when assumptions or threat models change. |
| Versioned standard | MCP 2026-07-28 message semantics. | Requirements for that revision, not every installed server. | Pin revision and test both endpoints and extensions. |
| Living implementation guidance | SDK adapter documentation. | Guidance that may change at the same URL. | Record access date, package version, and supported behavior. |
| Empirical study | A benchmark or user experiment. | Findings limited by sample, scaffold, task distribution, and method. | Preserve experimental conditions; do not promote scores to universal guarantees. |
| Product claim | A feature, preview status, region, or quota. | A candidate capability requiring deployment evidence. | Recheck before release and on announced change. |
| Legal or governance guidance | Jurisdiction-specific obligations. | Input to qualified review, not compliance certification. | Obtain current authoritative material and qualified interpretation. |
| Synthetic teaching example | A worked latency budget or scripted failure. | Reproducible mechanics, not a measurement of a real provider. | Keep fixtures, expected output, and limitations together. |

An access date is not a publication date. A page fetched today may describe a feature
published months ago. A standards release predating the book is a coverage correction,
not evidence that the world changed after publication.

## A dated compatibility snapshot

The following entries were checked against primary sources on 2026-11-27. They
identify what to test, not which product to buy or which features every SDK supports.

| Surface | Evidence snapshot | Design consequence | Required compatibility test |
|---|---|---|---|
| MCP core | [2026-07-28 changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) describes stateless requests, per-request metadata, discovery, and transport changes from 2025-11-25. | Keep wire adapters versioned; business state must not depend on a protocol session. | Old/current clients against old/current servers; refuse unsupported versions without dropping controls. |
| MCP Tasks | [Separate extension](https://modelcontextprotocol.io/extensions/tasks/overview) documents polling, intermediate input, terminal results, and cooperative cancellation. | Keep task handles scoped and durable; acknowledgment is not rollback. | Disconnect, restart, expiry, late result, and cancellation race. |
| Agent Skills | [Package specification](https://agentskills.io/specification) includes instructions and optional scripts/assets; `allowed-tools` is experimental. | Review provenance and execution separately from discovery. | Modified package digest, unauthorized script/tool, and disabled skill. |
| MCP Apps | [Host/UI extension](https://modelcontextprotocol.io/extensions/apps/overview) adds interactive tool-provided interfaces. | UI events are untrusted inputs; host isolation and consent require verification. | Keyboard approval, stale payload, denied tool, and data/egress boundaries. |
| OpenTelemetry GenAI | [Dedicated repository](https://github.com/open-telemetry/semantic-conventions-genai) and [v0.1.0 release](https://github.com/open-telemetry/semantic-conventions-genai/releases/tag/v0.1.0). | Map a stable internal event contract to a pinned convention version. | Queue/resume correlation, unknown fields, exporter loss, and pre-export redaction. |

The OpenTelemetry release was published on 2026-11-21, after the September manuscript
snapshot. The MCP revision above predates that snapshot. Do not confuse these timelines.
Do not extrapolate benchmark scores, adoption announcements, or a standards body's
support into universal production readiness.

## Build a deployment compatibility record

For each selected dependency, complete a record before release:

```text
capability: approved_source_search
owner: retrieval engineering
implementation: <service, SDK package, and exact version>
protocol_revision: <core revision plus extension revisions>
documentation_url: <primary source>
published_or_updated: <known date, or explicitly unknown>
last_verified: <date>
recheck_due: <date derived from volatility and release plan>
support_status: <GA, preview, experimental, or unestablished>
deployment: <region, tenant tier, identity mode, network restrictions>
invariants: <authority, retention, provenance, budget, cancellation>
test_evidence: <immutable run and fixture identifiers>
limitations: <known unsupported paths and residual risks>
replacement_and_rollback: <tested adapter and state compatibility>
```

Use `unestablished` when the documentation does not support a support-status claim.
Do not silently infer general availability from a tutorial or mark an entire product
as preview because one optional feature is preview. An installed version and a
documentation version may differ; both belong in the record.

## Keep the source ledger honest

The repository's source ledger tracks supported claims, chapters, access dates,
freshness, and editorial approval. `approved` means the source was accepted for a
bounded claim; it does not mean a feature is safe, compliant, current, or deployed.

1. Identify the exact claim and the primary source supporting it.
2. Record publication/update date separately from access date.
3. State the scope: normative contract, vendor report, experiment, or interpretation.
4. Check the chapter's version and wording against the source.
5. Add a compatibility test when a claim affects executable behavior.
6. Set a recheck date and owner for volatile dependencies.
7. Mark overdue or unresolved evidence explicitly; block claims of current readiness.

Never refresh every row's access date mechanically. That creates false evidence of
review. The September access dates retained elsewhere in the ledger are historical,
not an assertion that those pages were revisited for this edition.

Chapter 42's original Microsoft claim dates remain a historical candidate mapping.
Before deployment, replace the historical recheck window with current documentation
and measured identity, region, tool, workflow, and recovery tests. The book does not
certify the current compatibility of every Microsoft service.

## Turn research into a release decision

Separate three questions:

- **Can it speak the protocol?** A compatibility test checks messages and lifecycle.
- **Can it perform the task?** An evaluation checks useful outcomes under declared conditions.
- **May it act here?** Identity, policy, approval, and governance checks establish authority.

One successful request cannot answer all three. A safe release needs evidence from
each, with named owners and stop conditions.

| Trigger | Review required | Safe response while evidence is missing |
|---|---|---|
| New model or inference settings | Repeated task trials, tool choice, safety, context, cost, and latency. | Keep the prior tested route; do not auto-promote on a leaderboard. |
| New tool, skill, or server | Provenance, schema, effect class, identity, approval, and egress. | Quarantine the capability outside discovery and invocation. |
| Protocol or SDK upgrade | Wire compatibility, error mapping, cancellation, state, and rollback. | Keep an explicitly supported adapter or reject the operation. |
| Changed source permissions | Retrieval filters, cached results, memory, and artifacts. | Reauthorize; stale cached permission is not access. |
| Telemetry schema change | Redaction, correlation, retention, sampling, and export. | Preserve minimized local control evidence; flag telemetry gaps. |
| New jurisdiction or use case | Qualified legal/governance review and changed risk assumptions. | Do not expand the approved deployment scope. |

## Reader exercise: challenge an attractive announcement

Choose a primary-source feature announcement. Write four sentences:

1. What exactly was released, and when?
2. Which behavior does the evidence establish, under what conditions?
3. Which design assumptions or interfaces would change in your system?
4. Which test would you require before enabling it?

Then write what the announcement does **not** prove. If the answer is only
"the model is better," the evidence has not yet been translated into system design.

## Sources and connected chapters

- SRC-119: versioned MCP migration contract.
- SRC-120: evolving MCP Tasks extension.
- SRC-121: evolving Agent Skills package specification.
- SRC-122: evolving MCP Apps host/UI extension.
- SRC-123: version-sensitive OpenTelemetry GenAI conventions repository and release.
- [Chapter 18](../modules/04-reasoning-workflows-collaboration/chapters/18-interoperability-protocols.md):
  protocol-neutral domain boundaries and migration.
- [Chapter 30](../modules/07-production-architecture-operations/chapters/30-observability-and-sre.md):
  minimized internal events and telemetry adapters.
- [Chapter 35](../modules/08-scale-economics-lifecycle/chapters/35-continuous-improvement.md):
  change management, canaries, compatibility, and retirement.
- [Chapter 42](../modules/10-microsoft-synthesis-capstone/chapters/42-northstar-on-microsoft-stack.md):
  historical candidate platform mapping and acceptance evidence.
