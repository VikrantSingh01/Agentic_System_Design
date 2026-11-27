# Chapter 28: Reference Architecture

> Status: reviewing
> Owner: Agentic System Design maintainers
> Last verified: 2026-11-27

**On this page**

- [Understand the idea](#the-problem): problem, objectives, first pass, picture, and vocabulary
- [Build the mechanism](#how-it-works): how it works, engineering detail, and Python
- [Apply it](#microsoft-implementation): implementation choices, failures, safety, and evaluation
- [Practice and continue](#review-questions): review, exercises, lab, recap, and sources

## The problem

Northstar has a tested runtime, retrieval, tools, policy, and durable workflow. A production
system still fails if two parts both assume the other owns authorization, or if no part owns
retention. A product diagram cannot answer who is responsible when a report crosses a trust
boundary.

## Learning objectives

By the end of this chapter, the reader can:

- separate Northstar's data plane from its control plane;
- assign every production responsibility to exactly one boundary;
- compare consolidated and separated deployments; and
- validate ownership, context propagation, trust, and replacement contracts offline.

## First pass

Think of a well-run library. A front desk accepts requests, librarians coordinate research,
specialists find material, archives keep records, and managers set rules. Each station has a
clear job. The analogy stops here: software needs typed interfaces, machine identities,
tenant context, failure isolation, and measurable replacement rules. A friendly label on a
box enforces none of those things.

## Picture the idea

> **Optional interactive visual: the full 12-scene production journey.** In a local
> copy of this repository, open [the offline animation](../../../visuals/agent-system-journey/index.html)
> directly in a desktop browser, or read [its transcript](../../../visuals/agent-system-journey/transcript.md).
> It starts paused and never autoplays, so playback is optional. The static Mermaid
> diagrams and prose below remain a complete fallback.

**Diagram D1: Beginner path: follow one request through the system.**

```mermaid
flowchart LR
    U[Researcher] --> A[Front door: admit request]
    A --> R[Coordinator: run task]
    R --> S[Specialists: model, retrieval, tools]
    R --> D[Records: state and artifacts]
```

**Takeaway:** begin with one request path and one plain responsibility per boundary.

**Equivalent text description:** (1) a researcher submits a request; (2) admission checks it;
(3) the runtime coordinates work; (4) specialist gateways provide bounded capabilities; and
(5) stores preserve authoritative state and artifacts.

**Diagram D2: Canonical Northstar layers, not a list of microservices.**

```mermaid
flowchart TB
    subgraph CP[Control plane: administrative authority]
        G[Policy, identity, retention and budgets]
        E[Evaluation, release manifest and deployment]
    end
    subgraph DP[Data plane: request execution]
        L0[L0 Experience] --> L1[L1 Admission and task contract]
        L1 --> L2[L2 Durable coordination and context]
        L2 --> L3[L3 Policy-enforced capability adapters]
        L3 --> L4[L4 Models, authorized sources, effect targets]
        L2 <--> L5[L5 Durable records and artifacts]
    end
    G -->|validated versions| L1
    G -->|recheck authority| L3
    E -->|compatible release| L2
    DP -->|minimized signals| O[Telemetry pipeline]
```

**Takeaway:** administrative decisions enter through a versioned control plane; untrusted
request content stays in the data plane and reaches telemetry only after redaction.

**Equivalent text description:** the control plane supplies approved configuration and
compatible releases. A request travels from experience through admission, coordination,
capability adapters, and dependencies; coordination also commits durable records. Telemetry
receives minimized signals. No dependency response or prompt can edit administrative policy.

**Diagram D3: Engineering deep dive: typed request and evidence sequence.**

```mermaid
sequenceDiagram
    participant A as Admission
    participant W as Workflow
    participant R as Retrieval
    participant M as Model gateway
    participant E as Evaluation
    participant S as Artifact store
    A->>W: Task plus tenant, principal, policy, budget
    W->>R: Authorized source query
    R-->>W: Versioned cited passages
    W->>M: Bounded context
    M-->>W: Untrusted draft
    W->>E: Draft and observable evidence
    E-->>W: Gate result
    W->>S: Versioned report or warning
```

**Takeaway:** context and evidence cross typed boundaries while authority remains outside the
model.

**Equivalent text description:** admission supplies scoped context, the workflow retrieves
authorized passages, the model returns an untrusted draft, evaluation checks observable
evidence, and the workflow stores a versioned result.

## Vocabulary

| Term | Plain-language meaning |
|---|---|
| Responsibility boundary | Where one component's duty ends and a typed contract begins. |
| Data plane | Components that process requests, documents, model calls, tools, and run state. |
| Control plane | Components that set policy, configuration, ownership, and releases. |
| Gateway | A narrow boundary that validates and mediates access to a capability. |
| Adapter | Replaceable translation between a domain contract and a provider interface. |
| Workload identity | The machine identity used by a running component. |
| Trust boundary | A crossing where identity, data, and policy must be rechecked. |
| Failure domain | Work that can fail together because it shares a dependency. |

## How it works

Trace the synchronous request path first. Add asynchronous workflow, administrative, and
evidence paths separately. Northstar starts with one organization, one tenant, one primary
region, approved sources, and internal publication only. Tenant-qualified keys and denial
tests remain required even before a second tenant exists.

An authenticated task envelope carries `tenant_id`, `principal_id`, `run_id`,
`deadline_at`, `policy_version`, `release_manifest_id`, classification, approved source
scope, permitted destination, and remaining step/token/cost ceilings. A trace identifier is
correlation, not proof of identity. Workload credentials stay in the transport/provider
adapter, never in the envelope, model context, or queue body. Model output and retrieved text
are untrusted data; they cannot select credentials, rewrite policy, or invoke a tool directly.

A component catalog records owner, interface, principal, data class, trust boundary, failure
mode, and replacement path. Ownership is not hosting: a managed service may run code while
Northstar still owns domain policy and evidence. Split a component only for a measured
security, scaling, ownership, lifecycle, or isolation reason. A consolidated deployment is a
valid starting point when its logical boundaries remain testable.

## Engineering deep dive

### One map, several deployment choices

The map below is the canonical logical decomposition for Chapters 28–32. A layer names a
responsibility, not a process, container, team, or database.

| Layer | Northstar responsibility and contract | What it must not own |
|---|---|---|
| L0 Experience | Submit bounded task; display draft, citations, approval status and authoritative outcome | Workload credentials or a claim that a generated answer proves publication |
| L1 Admission | Verify caller; derive tenant from trusted identity; validate `TaskSpec`; reserve quota; commit task plus ready event | Trust client-supplied tenant or acknowledge work before durable acceptance |
| L2 Coordination | Claim run; reconstruct bounded context; advance state machine; charge budgets; checkpoint; schedule approval and reconciliation | Treat model text or a sampled trace as durable truth |
| L3 Capabilities | Independent policy decision; authorized retrieval; model adapter; schema-valid tool gate; exact-payload approval check | Bypass current authorization because an earlier call passed |
| L4 Dependencies | Approved source systems, chosen model endpoint, internal publication target | Modify Northstar policy or issue execution credentials through returned text |
| L5 Records | Transactional tasks, checkpoints, intents, receipts and outbox; separate artifact objects; derived index/cache | Use an eventually consistent index to decide whether an effect happened |
| Cross-cutting operations | Minimized telemetry, audit export, access review, restoration and incident ownership | Turn telemetry export into administrative authority |
| Control plane | Versioned policy, identities, connector allowlists, retention, budgets, evaluation and compatible release promotion | Accept a retrieved instruction as a policy update |

A sensible initial hosting plan is **four application deployment units**, not sixteen
microservices: (A) experience/API containing L0/L1 and approval endpoints; (B) worker containing
L2 plus read-only retrieval/model adapters; (C) effect executor containing the effectful L3
gateway; (D) administrative/release and maintenance jobs. A queue, transactional store,
artifact store, and telemetry collector are supporting infrastructure. The policy library
may run in A/B/C while D owns its approved configuration. Separate C because publication
credentials must not be reachable from the model worker; separate D because administrative
write privileges must not be reachable from request execution.

The offline companion co-locates more of these logical contracts for teaching. It is not a
production isolation boundary. One process can validate interface ownership, but code in
that process can generally reach its credentials and memory. Stronger isolation requires
separate principals/processes plus network and storage access controls. Split retrieval or
model hosting later only when measured saturation, egress policy, ownership, or failure
isolation justifies the extra deployment and on-call burden.

### Follow one admitted task through identity, context, and events

Consider synthetic task `run-204` from principal `researcher-a`, tenant `org-a`, using three
approved source versions and report version 1:

1. **Admit.** API verifies caller and effective source scope, creates the immutable task
   specification, and commits `pending` plus `TaskReady` in one database transaction.
   Return a run ID and status location, not a completion promise.
2. **Deliver.** An outbox relay publishes a small versioned envelope with event ID, run ID,
   checkpoint version and correlation context. It may publish twice after a crash.
   The queue conveys notification, not the sole copy of task state.
3. **Claim.** Worker authenticates with its own identity, loads the tenant-qualified task,
   conditionally acquires a lease/fencing token, checks expiry, cancellation and current
   authority, and reconstructs working context. Queue headers never override stored identity.
4. **Observe and propose.** Retrieval intersects source permissions before content enters
   context. Model receives bounded passages and typed observations, not credentials or the
   full event log. A proposal returns through schema and policy validation.
5. **Approve and execute.** Store an immutable report and exact action digest; a distinct
   reviewer approves that digest, destination, version and expiry. Effect executor rechecks
   current policy, source access, principal and approval, then records durable intent before
   calling the target with a stable scoped idempotency key.
6. **Commit and notify.** Persist authoritative receipt, checkpoint transition and outcome
   event transactionally. A user-visible report reference is resolvable only after its object
   exists. Settle queue delivery after the durable boundary, and reconcile unknown outcomes
   rather than regenerating a proposal or inventing success.

The [transactional outbox guidance](https://learn.microsoft.com/en-us/azure/architecture/databases/guide/transactional-out-box-cosmos)
supports committing domain change and notification together; it does **not** make a
remote publish atomic with Northstar's database. Chapter 29 works the remaining crash gap.
[W3C Trace Context](https://www.w3.org/TR/trace-context/) specifies tracing propagation,
not authorization; Chapter 30 defines its privacy-safe use across queue attempts.

### Boundary acceptance evidence

For each row in the map, name owner, transport identity, stored data class, region, dependency
deadline, failure domain, and degraded behavior. Exercise an adapter replacement against the
same task/receipt contract, rather than promising vendor neutrality by diagram.
An API outage stops new admission but must not erase accepted work; a model outage pauses
generation without disabling approval lookup; a telemetry outage cannot imply publication
failure or success. Mandatory audit durability may block new effects even when sampled traces
are unavailable. A stale policy snapshot pauses effect execution, not the policy checks.

Candidate capacity, product, isolation tier, SLO, RPO, and RTO choices remain subject to
representative testing. Architecture evidence here is logical ownership, not a benchmark.

## Build it in Python

This Python 3.11 lab is offline and deterministic:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Component:
    name: str
    owns: tuple[str, ...]
    interface: str
    principal: str
    data_class: str
    replacement: str


REQUIRED = {"runtime", "model", "tools", "policy", "data", "evaluation",
            "telemetry", "deployment", "administration"}


def validate(components: tuple[Component, ...], edges: tuple[tuple[str, str], ...]) -> None:
    owners = {item: [] for item in REQUIRED}
    for component in components:
        assert all((component.interface, component.principal, component.replacement))
        for item in component.owns:
            owners[item].append(component.name)
    assert all(len(names) == 1 for names in owners.values()), owners
    assert ("model", "tools") not in edges
    assert ("telemetry", "control") not in edges


catalog = tuple(
    Component(name, (duty,), f"{duty}.v1", f"id-{duty}", "D1", "adapter-test")
    for name, duty in ((f"c-{duty}", duty) for duty in sorted(REQUIRED))
)
validate(catalog, (("runtime", "model"), ("runtime", "tools")))
print("PASS: single ownership and forbidden edges validated")
```

Expected output: `PASS: single ownership and forbidden edges validated`.

## Microsoft implementation

On Azure, [managed identities](https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/overview)
can authenticate supported workloads to authorized downstream resources without embedding
credentials. They do not automatically enforce a researcher's document permissions.
Use separate least-privilege identities for admission, generation, publication and
administration, and verify resource scopes and token audiences. The
[Cosmos DB outbox example](https://learn.microsoft.com/en-us/azure/architecture/databases/guide/transactional-out-box-cosmos)
requires domain records and outbox entries in the same transactional scope; its batch
transaction cannot cross logical partitions. A relational implementation is another option.
These are replaceable mappings, not selected products. Reverify service support, regions,
identity and data handling within 30 days of a production release.

## How leading teams approach it

The official outbox example makes the commit-to-notification gap explicit; managed identity
documentation distinguishes human and workload identity. Northstar combines these ideas with
its own source-scope, approval and recovery contracts. Do not copy a provider's product graph
and assume it establishes end-user authority or a useful failure domain.

## Failure lab

Seed four defects: remove `administration`, give `policy` to two components, add a direct
`("model", "tools")` edge, and route telemetry to control without redaction. Each must fail
the catalog or graph check. Recovery restores one owner and routes all capability calls
through the runtime and gateways.

## Security and safety testing

Use synthetic D1 records. Attempt to let retrieved text change `policy_version` and let a
shared workload identity call both retrieval and administration. Expected result: both paths
are denied. Evidence is a typed denial event containing IDs and policy version, never source
body or private reasoning.

## Evaluation

Acceptance requires 100% required-responsibility coverage, exactly one owner per duty, 100%
required context propagation, zero forbidden edges, one replacement test per adapter, and no
regression against Chapter 19 quality, safety, latency, or cost gates. Candidate service
targets remain unmeasured.

## Production checklist

- [ ] Data and control planes are separate.
- [ ] User and workload identities are distinct.
- [ ] Every duty has one owner and typed interface.
- [ ] Trust boundaries, data classes, and failure domains are labeled.
- [ ] Telemetry is redacted before export.
- [ ] Consolidated and separated deployments are compared.
- [ ] Product, capacity, SLO, RPO, and RTO decisions have owners.

### Production implications

Architecture ownership becomes an operating obligation: boundary owners maintain contract
tests, review access, respond to failures, and approve replacement. New components are not
admitted until their scaling, security, lifecycle, and failure-isolation benefit is measured.

## Review questions

1. Why is ownership different from hosting?
2. Which context must cross a tool boundary?
3. When does splitting a component improve the design?

## Try it safely

Write each Northstar responsibility on a card and each component on an envelope. Put every
card in exactly one envelope, then mark interfaces and trust crossings. Success means no card
is missing or duplicated. Use no account, provider, or real data.

## Common misunderstanding

A cloud service diagram is not a reference architecture. Product boxes do not establish
responsibility, identity, data handling, or failure contracts.

## Recap and next step

- Start from a request and add boundaries only for explicit requirements.
- Keep authority and administration outside untrusted data paths.
- Make ownership, context, failure, and replacement testable.
- Hand the dependency graph and failure domains to Chapter 29 for resilience design.

## Design exercise

Compare one-process and separated deployments for Northstar. Score security isolation,
operational cost, scaling, replacement, and failure blast radius. Choose the simpler option
unless a measured requirement justifies separation, and list unresolved decisions.

## Hands-on lab

Run the Python catalog, then follow the
[offline Northstar companion](../../../case-study/northstar/README.md).
Its separate synthetic publisher demonstrates why an outcome receipt is not a model claim;
it does not implement the four-unit deployment above. The companion is a deterministic,
one-pass search-and-template baseline with separate SQLite stores. Its synthetic `Context`
is test data, not authentication; it implements neither an autonomous loop nor a distributed
runtime. Production envelopes, workload identities and deployment isolation in this chapter
are design contracts, not guarantees supplied by that fixture. Add trust-boundary and
required-context fields, then create tests for
an orphaned retention duty, shared identity, direct model-to-tool call, and unredacted
telemetry. Cleanup means deleting only the local synthetic practice file.

## Sources

- **SRC-134** - Microsoft, [Managed identities for Azure resources](https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/overview). Workload authentication and downstream authorization; volatile, checked 2026-11-27.
- **SRC-135** - Microsoft, [Transactional Outbox with Azure Cosmos DB](https://learn.microsoft.com/en-us/azure/architecture/databases/guide/transactional-out-box-cosmos). Domain/event atomicity and single-partition batch scope; evolving, checked 2026-11-27.
- **SRC-136** - W3C, [Trace Context](https://www.w3.org/TR/trace-context/). Trace propagation headers, not an identity protocol; Recommendation, checked 2026-11-27.

**Navigation:** [Previous: Chapter 27: Responsible AI and Governance](../../06-security-safety-governance/chapters/27-responsible-ai-governance.md) | [Module 07 overview](../README.md) | [Next: Chapter 29: Reliability Engineering](29-reliability-engineering.md)
