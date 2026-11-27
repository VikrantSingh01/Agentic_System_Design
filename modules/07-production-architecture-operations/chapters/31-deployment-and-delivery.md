# Chapter 31: Deployment and Delivery

> Status: reviewing
> Owner: Agentic System Design maintainers
> Last verified: 2026-11-27

**On this page**

- [Understand the idea](#the-problem): problem, objectives, first pass, picture, and vocabulary
- [Build the mechanism](#how-it-works): how it works, engineering detail, and Python
- [Apply it](#microsoft-implementation): implementation choices, failures, safety, and evaluation
- [Practice and continue](#review-questions): review, exercises, lab, recap, and sources

## The problem

A build reaches production, but its checkpoint reader cannot resume runs created by the old
worker. Deployment succeeded while service recovery failed. Northstar must release code,
configuration, models, prompts, policy, evaluators, connectors, and infrastructure as one
compatible, evidenced change.

## Learning objectives

The reader can define a reproducible artifact, version a release manifest, promote through
gates, compare a canary with an accepted version, and roll back without stranding durable
runs or hiding evidence.

## First pass

A store replaces one checkout lane and compares it with lanes that still use the accepted
process. Only a good result permits wider replacement. The analogy stops because software
releases include stored state, in-flight work, identities, secrets, compatibility windows,
and several independently versioned artifacts.

## Picture the idea

```mermaid
flowchart LR
    A[Accepted lanes] --> C[One changed lane]
    C --> M[Compare outcomes]
    M -->|passes| W[Widen release]
    M -->|breach| R[Return to accepted lane]
```

**Takeaway:** expose a change narrowly and promote only from measured user outcomes.

**Step by step:** keep an accepted version, send a controlled slice to the
canary, compare required measures, widen only on acceptance, and return traffic on breach.

```mermaid
flowchart LR
    S[Source] --> B[Isolated build]
    B --> P[Immutable artifact and provenance]
    P --> H{Named hard invariants}
    H -->|any fail| X[Block promotion]
    H -->|all pass| T[Aggregate soft quality measures]
    T -->|below threshold| X
    T -->|passes| D[Development]
    D --> Q[Test stage]
    Q --> C[Production-like canary]
    C --> F[Full release]
```

**Takeaway:** build once, attach evidence, and promote the same identified artifact.

**Step by step:** source enters an isolated build; one immutable artifact gets
provenance. Safety, security, privacy, redaction, compatibility, operations, and authorization
must each pass. Only then may soft quality measures aggregate. The same digest moves through
development, test, canary, and full release only when both stages pass.

```mermaid
flowchart TD
    B[Canary breach] --> H[Halt traffic growth]
    H --> K{State compatible?}
    K -->|yes| R[Route to accepted version]
    K -->|no| P[Pause or drain durable runs]
    P --> F[Roll forward data or restore compatible code]
    R --> V[Verify service measures and resume]
    F --> V
    V --> E[Preserve release evidence]
```

**Takeaway:** rollback is a compatibility procedure, not merely changing a traffic pointer.

**Step by step:** detect a breach, stop expansion, classify state
compatibility, route back when safe or pause work and repair compatibility, verify recovery,
then preserve the decision record.

## Vocabulary

| Term | Plain-language meaning |
|---|---|
| Reproducible artifact | Identified output that can be rebuilt and verified from declared inputs. |
| Provenance | Evidence of where an artifact came from and which checks it passed. |
| Infrastructure as code | Reviewed, declarative description of infrastructure. |
| Release manifest | Versions and evidence that define one releasable system. |
| Compatibility window | Period in which old and new producers and consumers interoperate. |
| Canary | Small controlled release used before wider promotion. |
| Rollback / roll-forward | Return to an accepted version / repair by advancing safely. |

## How it works

Build once in isolation and promote by immutable digest, never by mutable tag. The release
manifest identifies application, infrastructure, configuration, model, prompt, policy,
evaluator, event, schema, and tool-contract versions plus test, scan, evaluation, approval,
and provenance evidence. Configuration is separate from code but versioned and validated.

Use workload identity or approved secret injection. Credentials never enter source, images,
prompts, fixtures, telemetry, or manifests. Infrastructure changes include compute, identity,
network, data, telemetry, and policy boundaries and receive review.

## Engineering deep dive

Promotion gates cover deterministic tests and representative evaluation plus named hard
invariants for safety, security, privacy, redaction, data compatibility, operational readiness,
and authorized approval. Every hard invariant is evaluated separately; one failure blocks
promotion and cannot be hidden by averaging it with passing checks. A canary states its
hypothesis, population, minimum evidence, thresholds, comparison method, and automatic stop.
Soft quality measures such as task success and latency may aggregate only after every hard gate
passes. Missing telemetry or failed redaction blocks promotion.

Define old-worker and in-flight-run behavior for every event, checkpoint, API, prompt, model,
policy, and schema version. Some changes roll back; others need expand-and-contract,
dual-read, drain, pause, restore, or roll-forward. Deployment rollback cannot undo an
external consequential action.

### Release the canonical boundary map as a compatible set

Chapter 28 groups Northstar into API/experience, worker, effect executor and
administrative/maintenance deployment units. They need not restart together, but every
supported combination must have a compatibility contract. A worker pinned to a release
can finish its approved prompt flow while still obeying current revocation and policy
restrictions; “reproduce the old run” never means re-enable withdrawn authority.

| Manifest entry | Example evidence and compatibility question |
|---|---|
| Code/image and infrastructure digests | Which API/worker/executor combinations can run with current identities, networks and store layout? |
| Task/event schema and producer/consumer versions | Can a queued event from the accepted release still decode after rollout or rollback? |
| Checkpoint readers and writer mode | Can every scheduled worker read each active run, and can the designated rollback image read newly written state? |
| Artifact/report/approval payload schema | Does canonical digest calculation remain identical; does a changed report require new review? |
| Prompt/template, model and evaluator versions | Which are pinned per run; is a changed evaluator comparable to baseline outcomes? |
| Policy/identity/connector versions | Which snapshots explain prior decisions; which current restrictions must be rechecked before an effect? |
| Telemetry schema and GenAI convention commit | Can accepted/canary signals be compared without renamed series or changed content capture? |
| Evidence and authority | Test results, restore drill, independent hard gates, approver and emergency owner |

Entries identify immutable inputs or explicit provider versions, not secrets or prompt
bodies. A model alias may move even when the container digest is fixed: record the provider
response model/version when available, and do not promise bit-for-bit generation. Reproducible
build inputs and pinned contracts are stronger than a claim of deterministic external AI.

### Worked expand-and-contract rollout

The following R7/R8 versions, traffic rates, counts and timings are **synthetic release
planning inputs, not measurements**. Accepted R7 reads/writes checkpoint v1; candidate R8
reads v1/v2. Its new optional `context_manifest_ref` must not silently change approval-digest
semantics.

1. **Expand.** Add nullable data fields and deploy R8's dual reader. Keep the writer on v1.
   Run the old/new task, event, checkpoint, artifact and receipt matrix; an old reader must
   not encounter a new required field or reinterpret an effect key.
2. **Canary new runs.** Route 5% of eligible new runs to R8 by stable run assignment, not
   by individual HTTP request. Keep in-flight R7 runs on compatible workers; a generation
   retry does not switch prompt/model versions opportunistically.
3. **Compare and soak.** Require, for example, 1,000 completed eligible runs per cohort,
   required recovery scenarios and a representative workload mix. At a synthetic offered
   rate of 1 run/s and 5% routing, collecting 1,000 canary runs alone takes about
   `1,000 / 0.05 = 20,000 s`, or 5.6 h before failures/approval waits. Five minutes of green
   infrastructure is not this evidence.
4. **Widen without contracting.** After every hard gate passes, compare quality, cost,
   queue age and end-to-end outcomes. A synthetic accepted quality rate of 98.0% versus
   canary 95.5% breaches a predeclared maximum 2 percentage-point regression. That guard
   is an example decision rule, not statistical proof; declare confidence method and sample
   adequacy before observing results. Both cohorts use the same evaluator version and
   permission-aware scoring.
5. **Cross the writer boundary deliberately.** Before enabling v2 writes, prepare an accepted
   rollback image R7.1 that can read v2, or explicitly accept that R7 alone is no longer a
   whole-service rollback target. Inventory active checkpoint versions and test resume.
6. **Backfill, verify, then contract.** A resumable migration with version checks fills
   context references, verifies object existence and counts, then removes v1 only after
   old workers, queues, delayed messages and retained resumable runs have drained or
   passed an approved migration. Preserve compatible readers for restore archives.

```mermaid
flowchart LR
    A[R7 reader 1 writer 1] --> B[R8 readers 1 and 2 writer 1]
    B --> C{Safe rollback reader ready?}
    C -->|no| P[Keep writer 1 or pause]
    C -->|yes| D[Enable writer 2]
    D --> E[Drain or migrate old runs]
    E --> F[Contract only with evidence]
```

**Takeaway:** deploying a dual reader and enabling a new writer are different risk boundaries.

**Equivalent text description:** R7 uses v1 state; R8 first reads both versions while still
writing v1. Without a compatible rollback reader, stay in that mode or pause. Only then enable
v2, migrate/drain old work, and contract once retained recovery paths are compatible.

### Rollback runbook by state, not just by traffic

| Change or stored state | Safe response on breach |
|---|---|
| R8 running but all checkpoints still v1 | Halt new assignment; route new runs to R7; stop lease acquisition and drain compatible R8 work |
| Any v2 checkpoint exists and R7 reads only v1 | Do not send it to R7; use verified R7.1/R8 readers, pause v2 runs, or roll forward |
| Additive event v2 with tested tolerant v1 consumers | Follow the declared compatibility rule; retain raw envelope until successful decoding |
| Required-field/event meaning changed | Separate consumer routing/version or drain; quarantine unsupported versions rather than guessing |
| Prompt/model/evaluator changed | Pin in-flight generation or explicitly restart before approval; invalidate approval if exact payload changes |
| Policy or principal revoked | Enforce current denial on every new effect; do not roll back the revocation with application code |
| Target effect committed, local receipt absent | Reconcile by stable key/digest as in Chapter 29; do not resend because traffic moved |
| Destructive data migration | Traffic rollback cannot restore removed data; use tested restore/roll-forward with receipt reconciliation |

Stop promotion first, freeze dangerous writer modes, and snapshot the active-version inventory
and release decision evidence. Revoke publication privileges only if needed for containment,
while retaining restricted read-only receipt lookup. Workers stop acquiring new leases, commit
safe checkpoints and settle completed deliveries; forced termination relies on tested
redelivery/reconciliation, not graceful shutdown alone.

Verify recovery through outcome SLIs, current authorization, queue age, compatible resume and
artifact/receipt integrity. Do not delete failed-canary audit history, alter receipt keys, or
route users to an old report schema they cannot decode. Database restore requires a consistency
point across checkpoints, artifacts and outbox, plus target receipt lookup before effects resume.

### Promotion gates include operational and privacy compatibility

Require independent pass/fail evidence for denied source access, cross-tenant access,
exact-payload approval, crash reconciliation, cancellation, budget preservation, old/new
resume and restore. A seeded secret in telemetry blocks promotion even if latency improves.
Missing spans may prevent a valid cohort comparison; mandatory audit loss is a hard failure.
Prove that turning off an unneeded content capture option does not disable the audit trail.

The [safe deployment guidance](https://learn.microsoft.com/en-us/azure/well-architected/operational-excellence/safe-deployments)
supports small, quality-gated changes, progressive exposure and halting on failed health.
Northstar adds domain gates for state/effect compatibility; a platform's rollout success
cannot prove those gates.

## Build it in Python

```python
from dataclasses import dataclass
from hashlib import sha256


@dataclass(frozen=True)
class Release:
    version: str
    payload: bytes
    checkpoint_readers: tuple[int, ...]
    gates: tuple[str, ...]

    @property
    def digest(self) -> str:
        return sha256(self.payload).hexdigest()


@dataclass(frozen=True)
class HardInvariants:
    safety: bool
    security: bool
    privacy: bool
    redaction: bool
    compatibility: bool
    operations: bool
    authorization: bool

    def failed(self) -> tuple[str, ...]:
        return tuple(name for name, passed in self.__dict__.items() if not passed)

    def all_pass(self) -> bool:
        return not self.failed()


REQUIRED = {"tests", "evaluation", "security", "privacy", "operations"}


def promote(
    accepted: Release,
    canary: Release,
    hard: HardInvariants,
    soft_quality: tuple[float, ...],
) -> Release:
    assert REQUIRED <= set(canary.gates)
    assert 1 in canary.checkpoint_readers
    if not hard.all_pass():
        return accepted
    assert len(soft_quality) >= 4
    if sum(soft_quality) / len(soft_quality) < 0.85:
        return accepted
    return canary


accepted = Release("1", b"accepted", (1,), tuple(sorted(REQUIRED)))
canary = Release("2", b"candidate", (1, 2), tuple(sorted(REQUIRED)))
failed_safety = HardInvariants(False, True, True, True, True, True, True)
# Regression: six passing booleans once averaged above 0.85 and hid failed safety.
assert sum(failed_safety.__dict__.values()) / 7 > 0.85
assert failed_safety.failed() == ("safety",)
result = promote(accepted, canary, failed_safety, (1.0, 1.0, 1.0, 1.0))
assert result.digest == accepted.digest
passing = HardInvariants(True, True, True, True, True, True, True)
assert promote(accepted, canary, passing, (0.9, 0.9, 0.9, 0.9)) == canary


def can_resume_all(release: Release, active_checkpoint_versions: tuple[int, ...]) -> bool:
    return set(active_checkpoint_versions) <= set(release.checkpoint_readers)


assert can_resume_all(accepted, (1, 1))
assert can_resume_all(canary, (1, 2))
assert not can_resume_all(accepted, (1, 2))
# A traffic rollback cannot hand a v2 run to the accepted v1-only reader.
rollback_reader = Release("1.1", b"accepted-dual-reader", (1, 2), tuple(sorted(REQUIRED)))
assert can_resume_all(rollback_reader, (1, 2))
print("PASS: hard invariants block independently before soft quality aggregation")
```

This Python 3.11 simulation is deterministic, creates no service, and uses no secret.
Its version-set test is a compatibility guard, not an actual schema migration or statistical
canary. Production tests must decode and resume real retained checkpoint/event fixtures.

## Microsoft implementation

Azure's [safe deployment practices](https://learn.microsoft.com/en-us/azure/well-architected/operational-excellence/safe-deployments)
apply health-gated progressive exposure to code, infrastructure, feature flags and
configuration. A hosting platform may implement traffic routing and revision retention;
Northstar still owns checkpoint compatibility, report-digest semantics and receipt recovery.
Use [managed identities](https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/overview)
with separate deployment and execution scopes. Reverify support, identity and regions
within 30 days of release; no container platform is selected by this example.

## How leading teams approach it

The official safe-deployment guidance treats configuration and emergency changes as
production risk, not exceptions to validation. Northstar applies that principle to prompts,
policy, evaluator versions and telemetry settings as well as code. The manifest and state
compatibility decisions remain domain-owned.

## Failure lab

Reproduce a mutable tag, configuration drift, missing redaction gate, incompatible checkpoint
reader, undersized canary, and rollback that strands a run. Every defect must block promotion
or trigger a tested pause. The correction is a digest-bound manifest, complete gates,
minimum evidence, and explicit compatibility handling.

## Security and safety testing

Seed a credential-like marker in configuration and omit the privacy gate. Also run a candidate
with six passing hard invariants and failed safety. Expected result: each candidate fails before
canary traffic regardless of aggregate soft quality. Evidence names the failed invariant and
artifact digest, never the synthetic marker value.

## Evaluation

Require reproducible digest, complete provenance and gates, zero promotion with any failed hard
invariant, zero incompatible resume in the fixture matrix, seeded-regression detection,
false-promotion rate within the declared bound, logical rollback within candidate RTO, and 100%
resumable or safely paused durable runs. Soft quality, latency, and cost may aggregate only after
hard safety, security, privacy, redaction, compatibility, operations, and authorization pass.
RPO and RTO targets remain candidate until measured.

## Production checklist

- [ ] Build once and promote by digest.
- [ ] Code, configuration, policy, model, evaluator, and schemas are versioned.
- [ ] Secrets use identity or approved injection.
- [ ] Evaluation, security, privacy, compatibility, and operations gate release.
- [ ] Canary thresholds and minimum evidence are declared.
- [ ] Rollback, roll-forward, drain, pause, and durable-run paths are tested.

### Production implications

Release authority, artifact custody, environment access, emergency change, and rollback
ownership must be explicit. Delivery capacity includes time to evaluate canaries and recover
state, not only build throughput or deployment speed.

## Review questions

1. Why is deployment success weaker than user success?
2. Which changes cannot be handled by traffic rollback alone?
3. Why must missing release telemetry stop promotion?

## Try it safely

Order paper cards for source, build, provenance, tests, evaluation, security, privacy,
approval, canary, and release. Remove one card and decide whether promotion can continue.
Success means no required evidence can be bypassed.

## Common misunderstanding

A successful deployment proves only that an artifact reached an environment. It does not
prove reports remain correct, safe, private, reliable, or recoverable.

## Recap and next step

- Promote one immutable, evidenced artifact.
- Treat configuration and compatibility as release inputs.
- Canary on user, safety, reliability, latency, and cost measures.
- Chapter 32 integrates data evolution and restore with these gates.

## Design exercise

Choose rollback, roll-forward, dual-read, drain, or pause for changes to an API, checkpoint,
prompt, policy, and data schema. Defend each choice and specify the canary evidence required.

## Hands-on lab

Use the [offline companion](../../../case-study/northstar/README.md) to test receipt recovery
across worker restart before designing a rollout. Extend the simulation with manifests in
explicit repository-local scratch directories, environment promotion,
configuration validation, synthetic traffic routing, and durable-run versions. Seed each
failure above and assert cleanup removes only the chosen scratch directory and leaves no
process. The companion is not a deployment orchestrator.

## Sources

- **SRC-139** - Microsoft, [Safe deployment practices](https://learn.microsoft.com/en-us/azure/well-architected/operational-excellence/safe-deployments). Progressive exposure, health gates and halt/recovery; evolving, checked 2026-11-27.
- **SRC-134** - Microsoft, [Managed identities for Azure resources](https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/overview). Separate authorized workload identities; volatile, checked 2026-11-27.

**Navigation:** [Previous: Chapter 30: Observability and site reliability engineering (SRE)](30-observability-and-sre.md) | [Module 07 overview](../README.md) | [Next: Chapter 32: Data and State at Scale](32-data-and-state-at-scale.md)
