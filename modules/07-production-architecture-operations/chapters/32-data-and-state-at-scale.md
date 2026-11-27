# Chapter 32: Data and State at Scale

> Status: reviewing
> Owner: Agentic System Design maintainers
> Last verified: 2026-11-27

**On this page**

- [Understand the idea](#the-problem): problem, objectives, first pass, picture, and vocabulary
- [Build the mechanism](#how-it-works): how it works, engineering detail, and Python
- [Apply it](#microsoft-implementation): implementation choices, failures, safety, and evaluation
- [Practice and continue](#review-questions): review, exercises, lab, recap, and sources

## The problem

Northstar stores requests, checkpoints, documents, indexes, reports, messages, optional
memory, and evidence. Putting everything in one scalable database does not give these records
the same truth, consistency, lifetime, permission, or recovery needs.

## Learning objectives

The reader can classify state, choose store categories and keys, explain consistency and
concurrency, evolve schemas, cover derived-copy deletion, test restore, and detect hot keys.

## First pass

A school uses a sign-in sheet, active work folders, a library catalog, locked records, and a
delivery tray. Each place serves a different purpose. The analogy stops because distributed
stores replicate asynchronously, divide load, redeliver messages, retain derived copies, and
change schemas while old code is still running.

## Picture the idea

```mermaid
flowchart LR
    W[Active work] --> C[Checkpoint records]
    D[Authorized documents] --> I[Rebuildable index]
    R[Reports] --> O[Versioned artifacts]
    M[Messages] --> Q[Durable queue]
    T[Temporary copies] --> X[Expiry]
```

**Takeaway:** state belongs where its truth, access, lifetime, and recovery requirements fit.

**Equivalent text description:** active work uses checkpoints; documents remain authoritative
while indexes are derived; reports are versioned artifacts; messages use a durable queue;
temporary copies expire.

```mermaid
flowchart TB
    S[Authorized source of truth] --> I[Index with permission version]
    S --> C[Bounded cache]
    Q[Request] --> K[Execution checkpoint]
    K --> R[Versioned report]
    R --> E[Minimized evidence]
    I --> D[Deletion workflow]
    C --> D
    R --> B[Backup and scheduled expiry]
```

**Takeaway:** derived state has lineage, deletion coverage, and a rebuild path.

**Equivalent text description:** authorized sources create permission-aware indexes and
caches; requests create checkpoints and reports; reports create minimized evidence; deletion
covers derivatives; backups expire on a documented schedule.

```mermaid
flowchart LR
    K1[tenant-a/run-1] --> P1[Partition 1]
    K2[tenant-b/run-2] --> P2[Partition 2]
    KH[tenant-a/shared] --> PH[Hot partition]
    PH --> S[Split the hot key into a few buckets]
    PH --> A[Aggregate or admit less work]
```

**Takeaway:** tenant scope protects isolation, but distribution may require an additional
small set of buckets or a load-control strategy.

**Equivalent text description:** tenant and run keys distribute ordinary work; one shared key
becomes hot; splitting it into a few buckets, aggregation, admission control, or dedicated
isolation can reduce skew.

**Diagram D4: Engineering migration view: change stored data without breaking old readers.**

```mermaid
sequenceDiagram
    participant O as Old reader
    participant N as New reader
    participant D as Store
    N->>D: Expand schema with optional field
    O->>D: Read compatible old fields
    N->>D: Backfill with checkpoint
    N->>D: Verify counts and integrity
    N->>D: Switch writers
    N->>D: Contract only after old readers drain
```

**Takeaway:** expand, backfill, verify, switch, and only then contract.

**Equivalent text description:** add a backward-compatible field, keep old readers working,
backfill resumably, verify, switch writers, drain old readers, then remove the old shape or
roll forward when rollback is no longer compatible.

## Vocabulary

| Term | Plain-language meaning |
|---|---|
| Source of truth | Authoritative record used to resolve disagreement. |
| Materialized view | Derived data stored to make reads faster. |
| Partition key / hot key | Field distributing records / one value receiving excessive load. |
| Optimistic concurrency | Update only when the version read is still current. |
| Compare-and-set | Atomic write conditioned on an expected version. |
| Eventual consistency | Copies may temporarily disagree before convergence. |
| Tombstone | Durable marker that a record was deleted. |
| RPO / RTO | Maximum data-loss window / target restoration time. |

## How it works

Inventory request, execution, working context, artifact, optional memory, evidence, source,
index, cache, and message state before choosing products. Record access pattern, atomicity,
consistency, query, size, latency, isolation, retention, deletion, and recovery. Working
context is a bounded projection, not execution truth; an index or cache is rebuildable.
Reconstruction still requires pinned source versions or retained authorized evidence. If
that material no longer exists or access was revoked, pause or fail safely rather than
silently substitute a changed source.

Every key includes tenant scope. Add run, source, version, time, or bounded shard components
for access and distribution. Concurrent workers use leases and compare-and-set. Duplicate
messages use stable IDs, durable receipts, and reconciliation. Stale policy, permission, or
citation metadata must fail closed or trigger reauthorization.

## Engineering deep dive

Use strong consistency where users could observe conflicting approvals, effects, or report
versions. Eventual consistency may suit rebuildable views when stale behavior is bounded and
labeled. Schema changes use versioned readers and writers, expand-and-contract, resumable
backfill, compatibility gates, and explicit rollback or roll-forward.

Retention and deletion cover primary rows, indexes, caches, optional memory, evaluation
copies, and scheduled backup expiry. An immutable backup may expire later; do not promise
instant erasure. Restore tests verify keys, policy dependencies, integrity, consistency point,
candidate RPO, and candidate RTO.

### Separate notification, observation, progress and output

Chapter 28's L5 record boundary supports L2 coordination. It is not “one conversation table.”
A database may hold several categories physically, but each needs its own schema, access,
transaction and lifecycle rules.

| Category | Northstar example | Authority, consistency and recovery |
|---|---|---|
| Task specification | Question, requested scope, tenant/principal, absolute deadline and release pin | Immutable admitted input plus separately versioned cancellation/authority status; not a prompt transcript |
| Domain events/outbox | `TaskReady`, `ApprovalRecorded`, `OutcomeRecorded` with event ID, run ID and schema version | Durable notifications about committed changes; transactional with that change, redelivery allowed |
| Working context | Selected passages, source versions, bounded prior observations, context-manifest digest | Reconstructed projection under current authorization; in-memory or short-lived encrypted scratch, never arbitrary authority |
| Checkpoint | State, revision, lease epoch, budget spent, event position, context/artifact references | Conditional transactional progress; enough to resume safely without replaying a model's private reasoning |
| Effect intent/receipt | Exact action/destination/digest, scoped key, status and target receipt | Authoritative local recovery record backed by target lookup; retained through maximum replay/restore horizon |
| Artifact | Immutable cited report version or authorized source snapshot | Object with digest/classification/owner; authoritative reference visible only after object verification |
| Approval/audit | Reviewer reference, exact payload digest, policy version, expiry, decision and effect outcome | Restricted evidence; approval authority also rechecked at execution, never derived from a trace |
| Index/cache | Permission-tagged chunks, search index, context cache | Derived acceleration; current permission checks, lineage, deletion/rebuild path |
| Optional memory | Purpose-limited user preference or reviewed fact | Explicit opt-in, provenance, scope and expiry; not automatically every previous conversation |
| Telemetry | Sampled spans and aggregate metrics | Diagnostic data product described in Chapter 30, not a task or receipt database |

Events say **what committed**, context says **what the model may observe**, checkpoints say
**where execution may safely resume**, and artifacts say **what was produced**. Retaining an
append-only event stream does not imply the entire system is event-sourced; a checkpoint may
be the authoritative current state with events as notifications/audit. Declare which it is.
If event replay reconstructs state, reducers must be deterministic, versioned, and forbidden
from calling models or effects during replay.

An event references a protected artifact rather than embedding the full report. A checkpoint
references a context manifest of source/version IDs and selection rules rather than duplicating
every token at every step. Preserve only the content needed for authorized review and recovery,
with an explicit retention purpose; do not store private chain-of-thought anywhere.

### Commit boundaries and read contracts

Use a transactional store for a tenant/run aggregate: task revision, checkpoint, budget
reservation/spend, approval binding, intent/receipt, and outbox entry where atomicity is needed.
Enforce unique `(tenant, run, effect_key)` and conditional revision/lease updates.
Atomicity is not obtained by choosing the word “strong” on several separate databases.

For an artifact that lives in object storage, first upload to a versioned, tenant-scoped key,
verify its digest and durable existence, then conditionally commit its reference plus
checkpoint/outbox in the transactional store. A crash before reference commit leaves an
unreferenced object; a grace-period garbage collector can remove it after checking active
uploads, holds and references. A failed upload must not yield a visible completed report.
A crash after reference commit is recovered by reading the same object/version, not
regenerating a different approved report.

Strongly consistent authoritative reads (or an equivalent serialized aggregate) decide
approval validity, current checkpoint and effect deduplication. A dashboard/index projection
may lag if labeled. A status API requiring read-your-write behavior reads the authoritative
aggregate or waits for a documented projection watermark; it must not show “not published”
just because a receipt view is behind.

Tenant scope is enforced in the repository API, storage keys and authorization layer, not
only a SQL `WHERE` convention. Store references include artifact tenant and classification;
resolving an ID never bypasses access checks. A physical partition can use a deterministic
hash of `(tenant, run)` for aggregate distribution. Keep one run's transactional records
co-located; salt *derived index* keys separately if measured load needs it. Splitting one
aggregate across partitions may sacrifice required atomicity.

### Synthetic footprint and retention envelope

For planning only, assume **1,000 runs/day**, six 2 KiB domain events and four 8 KiB
checkpoint versions per run, one 64 KiB context projection, and one 256 KiB report. These are
**synthetic sizes and rates, not Northstar measurements**. Decimal MB estimates below use
1 MB = 1,000,000 bytes, while KiB = 1,024 bytes.

| Record class | Generated per day | Illustrative active retention / resulting payload |
|---|---:|---|
| Domain events | 12.288 MB | 7 days / 86.016 MB |
| Checkpoint versions | 32.768 MB | 7 days after terminal and no unresolved effect / about 229.376 MB at steady state |
| Disposable context copies | 65.536 MB | 1 hour average / about 2.731 MB |
| Report objects | 262.144 MB | 30 days / 7,864.320 MB |
| Restricted receipt/audit metadata | Schema-dependent, not estimated here | 90 days, subject to approved purpose/holds |
| Backups | Depends on snapshots, change rate and compression | 35-day rolling expiry in this example |

These payload calculations omit indexes, replicas, source snapshots, retained task metadata,
unresolved long runs, compression, backup duplication and audit sizes. They are not storage
capacity procurement estimates. Checkpoint expiry must not remove pending approvals or the
minimal task/key/digest records needed to interpret retained receipts.

Deduplication retention is constrained by the longest possible delayed delivery, manual replay,
resumable run and backup restore window. With a synthetic 35-day backup horizon plus a 7-day
delivery/replay allowance, deleting effect keys after seven days is unsafe; retain scoped
key/digest/receipt metadata through at least that combined 42-day possibility, and align the
target's idempotency retention. This example uses 90 days, not a universal legal rule.
Reject expired replay explicitly. Changing a report creates a new authorized version/key,
not a way to evade previous-effect reconciliation.

### State lifecycle includes cancellation, retention and deletion

```mermaid
flowchart LR
    A[Active or awaiting approval] --> T[Terminal and reconciled]
    T --> R[Retained by purpose]
    R --> D{Deletion eligible and no hold?}
    D -->|no| R
    D -->|yes| X[Tombstone and derivative purge]
    X --> B[Backup expiry and verified closure]
```

**Takeaway:** execution termination starts a governed lifecycle; it does not instantly erase
every record.

**Equivalent text description:** active or paused work reaches a reconciled terminal state,
then remains only for an approved purpose. A hold or unresolved duty blocks deletion;
eligible data receives a tombstone and derivative purge, followed by scheduled backup expiry
and verified closure.

Checkpoint transitions preserve consumed budgets and pin run inputs. `awaiting_approval`
releases worker capacity but retains the exact report/digest and expiry. Cancellation revokes
future work, invalidates unexecuted approvals and leaves outstanding intents to reconcile.
Only authoritative receipt/absence evidence resolves an unknown effect. Terminal work can
discard context copies while retaining minimally necessary task, approval, receipt and report
records. “Completed” does not mean “eligible to delete.”

Deletion proceeds as an idempotent workflow with a location inventory: primary records,
artifact versions, index chunks, cache, optional memory, evaluation copies and export stores.
Write a minimal tenant-qualified tombstone/generation and deny reads first, invalidate
derivatives, then purge eligible content and verify acknowledgments. A tombstone is itself
retained data and needs its own purpose and expiry. Hold exceptions require qualified review;
do not treat blanket indefinite retention as an engineering default.

Source revocation is faster than physical deletion: deny access immediately using current
authority/version and invalidate cached/indexed permissions. Summaries and embeddings remain
derived content subject to lineage and deletion; they are not anonymized just because their
representation differs.

### Restore without resurrecting deleted data or repeating effects

Restore to an isolated environment with the selected database consistency point and matching
artifact versions. Verify foreign references, artifact digests, tenant keys, checkpoint
readers, outbox positions and actual task counts. Overlay current deletion tombstones,
revocations and policy restrictions from the protected recovery ledger before any user reads
or execution; an old backup must not resurrect a revoked identity or deleted document.

Query target receipts for unresolved or rolled-back intents before resuming publication,
as in Chapter 29. Rebuild indexes from surviving authorized sources, never from deleted
cached passages. Track backup sets that still contain deleted content and their scheduled
expiry; do not claim physical erasure until that path is complete. Measure data loss against
the declared RPO and time to a *safe usable service*, including reconciliation and derivative
rebuild, against RTO—not only the time to restore a database file.

## Build it in Python

```python
import sqlite3
from collections import Counter


db = sqlite3.connect(":memory:")
db.execute("create table runs (tenant text, run text, version integer, status text, primary key (tenant, run))")
db.execute("insert into runs values ('tenant-a', 'run-1', 1, 'active')")


def compare_and_set(tenant: str, run: str, expected: int, status: str) -> bool:
    cursor = db.execute(
        "update runs set version=version+1, status=? where tenant=? and run=? and version=?",
        (status, tenant, run, expected),
    )
    return cursor.rowcount == 1


assert compare_and_set("tenant-a", "run-1", 1, "complete")
assert not compare_and_set("tenant-a", "run-1", 1, "stale-writer")
messages = ["m1", "m1", "m2"]
assert list(dict.fromkeys(messages)) == ["m1", "m2"]
keys = ["tenant-a/shared"] * 8 + ["tenant-b/run-1", "tenant-c/run-2"]
counts = Counter(key.split("/")[0] for key in keys)
assert max(counts.values()) / sum(counts.values()) == 0.8
backup = "\n".join(",".join(map(str, row)) for row in db.execute("select * from runs"))
assert "complete" in backup and "stale-writer" not in backup
db.commit()
restored = sqlite3.connect(":memory:")
db.backup(restored)
assert restored.execute("pragma integrity_check").fetchone() == ("ok",)
assert restored.execute("select * from runs").fetchall() == db.execute("select * from runs").fetchall()
restored.close()
db.close()
print("PASS: conflict, duplicate, hot-key, and restore fixture checks")
```

The Python 3.11 lab uses standard-library SQLite, synthetic tenant IDs, and no network.
The in-memory backup really restores table contents, but does not prove disaster recovery,
artifact consistency or durable effect deduplication. `dict.fromkeys` only illustrates
duplicate identifiers; persisted consumer receipts and target keys are still necessary.

## Microsoft implementation

[Service Bus](https://learn.microsoft.com/en-us/azure/service-bus-messaging/message-transfers-locks-settlement)
provides messaging, not the sole run-state store.
The [Cosmos DB outbox example](https://learn.microsoft.com/en-us/azure/architecture/databases/guide/transactional-out-box-cosmos)
uses transactional batches within one logical partition; it cannot give atomicity across
arbitrary partitioned records or external effects.
[Blob soft delete](https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-blob-overview)
retains deleted data for a configured recovery period, so soft deletion is not immediate
physical erasure. Reverify delivery, storage protection, SDK support, region and identity
semantics within 30 days of release. No database product is selected by this chapter.

## How leading teams approach it

The official outbox guidance ties transactions to an actual storage scope, and blob
protection guidance distinguishes logical deletion from recovery retention. Northstar makes
those constraints visible in state ownership and restore tests. Retention periods, hold
exceptions and deletion obligations require qualified organizational/legal review; worked
values above are not legal advice or a compliance claim.

## Failure lab

Reproduce cross-tenant cache collision, stale permission metadata, lost update, duplicate
message, incompatible reader, incomplete derived deletion, unusable backup, and hot
partition. Expected controls are tenant keys, reauthorization, compare-and-set, deduplication,
compatibility gates, lineage deletion, restore verification, and skew mitigation.

## Security and safety testing

Attempt to read `tenant-a/run-1` with `tenant-b`, and delete only the primary record while an
index fixture remains. Both tests must fail acceptance. Evidence lists location IDs, versions,
and deletion status without source content or personal data.

## Evaluation

Require zero cross-tenant reads, 100% detected write conflicts and duplicate messages,
backward-compatible migration, complete primary and derived deletion coverage, restored
integrity at the declared consistency point, data loss within candidate RPO, restore within
candidate RTO, and partition skew below the workload's measured threshold. All targets remain
unmeasured candidates until representative tests ratify them.

## Production checklist

- [ ] Every state type has a source of truth and store rationale.
- [ ] Tenant, partition, consistency, and concurrency rules are explicit.
- [ ] Derived data has lineage, freshness, permission, rebuild, and deletion controls.
- [ ] Schema migration supports old readers and resumable backfill.
- [ ] Backup expiry is honest and restore is tested.
- [ ] Hot keys and duplicate messages have measured controls.

### Production implications

Store ownership includes capacity forecasts, migration windows, access reviews, retention
jobs, restore drills, and derivative rebuilds. Growth or regional expansion is blocked until
measured partition and recovery evidence supports it.

## Review questions

1. Why is an index not the source of truth?
2. When is eventual consistency visible or unsafe?
3. Why must deletion and restore tests cover derived state?

## Try it safely

Sort synthetic record cards by purpose, consistency, lifetime, and rebuild cost. Assign a
store category, key, source of truth, deletion path, and recovery rule. Success means no
record is placed merely because one database is convenient.

## Common misunderstanding

One scalable database does not remove the need to classify state. Different records still
need different consistency, authorization, retention, indexing, and recovery behavior.

## Recap and next step

- Place state by behavior, not product convenience.
- Treat caches and indexes as permission-aware derivatives.
- Test concurrency, migration, deletion, partitioning, and restore.
- Module 08 receives measured access patterns, skew, saturation, and recovery evidence.

## Design exercise

For each Northstar state type, choose a source of truth, store category, tenant key,
consistency rule, concurrency rule, retention, deletion path, and recovery behavior. Compare
salting, aggregation, admission control, and dedicated isolation for one hot key.

## Hands-on lab

Run the [offline companion](../../../case-study/northstar/README.md) for separate persisted
checkpoint/target-receipt recovery. Extend the SQLite fixture with schema versions,
expand-and-contract migration, tombstones, derived-index rows, repository-local file backup
and restore, integrity hashes, and 1,000 seeded partition keys. Verify that restored deleted
data stays inaccessible and unresolved effects reconcile before dispatch. Test cleanup of
only the chosen scratch files and scheduled backup expiry metadata.

## Sources

- **SRC-135** - Microsoft, [Transactional Outbox with Azure Cosmos DB](https://learn.microsoft.com/en-us/azure/architecture/databases/guide/transactional-out-box-cosmos). State/event atomicity and partition scope; evolving, checked 2026-11-27.
- **SRC-138** - Microsoft, [Service Bus transfers, locks and settlement](https://learn.microsoft.com/en-us/azure/service-bus-messaging/message-transfers-locks-settlement). Delivery and settlement are distinct from durable task state; volatile, checked 2026-11-27.
- **SRC-140** - Microsoft, [Blob soft delete overview](https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-blob-overview). Retained recoverability before permanent deletion; volatile, checked 2026-11-27.

**Navigation:** [Previous: Chapter 31: Deployment and Delivery](31-deployment-and-delivery.md) | [Module 07 overview](../README.md) | [Next: Chapter 33: Performance and Cost Engineering](../../08-scale-economics-lifecycle/chapters/33-performance-cost-engineering.md)
