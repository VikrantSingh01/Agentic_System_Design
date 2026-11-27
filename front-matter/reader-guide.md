# How to Use This Book

This book is designed for a whole organization, not only for AI engineers. You do not need to
read all 42 chapters before using it. Start with the question your role must answer, follow the
focused path below, and return to deeper chapters when a decision needs evidence.

## Choose your depth

| Need | How to read |
|---|---|
| Learn the idea | Read **The problem**, **First pass**, **Picture the idea**, and **Vocabulary**. |
| Build or test it | Add **How it works**, **Engineering deep dive**, **Build it in Python**, **Failure lab**, and **Evaluation**. |
| Approve, fund, or govern it | Add **Production checklist**, **Design exercise**, source limitations, and the chapters for security, operations, economics, and product experience. |

## Paths by role

| Role | Start with | What you should be able to decide or produce |
|---|---|---|
| Student | [Chapters 1-8](#chapter-01), then [19](#chapter-19), [24](#chapter-24), and [41](#chapter-41) | Explain an agent loop, build a bounded agent, measure quality, find a threat, and critique its user experience. |
| Teacher | [Chapters 1-4](#chapter-01), [19-20](#chapter-19), [27](#chapter-27), and [41](#chapter-41) | Teach foundations, create measurable assignments, preserve student judgment, and review responsible classroom use. |
| Engineer | [Chapters 4-18](#chapter-04), then [28-40](#chapter-28) | Build typed runtime boundaries, production architecture, hybrid routing, performance controls, fault tolerance, MCP tool selection, and secure delivery. |
| Tester | [Chapters 19-23](#chapter-19), [29](#chapter-29), [38](#chapter-38), and [40](#chapter-40) | Design evaluation sets, test trajectories and outcomes, inject faults, test security controls, and define release evidence. |
| Security professional | [Chapters 24-27](#chapter-24), then [38-40](#chapter-38) | Threat-model data and authority flows, constrain tools, test adversarial cases, verify provenance, and stop unsafe releases early. |
| Product manager | [Chapters 1](#chapter-01), [19](#chapter-19), [23](#chapter-23), [27](#chapter-27), [33](#chapter-33), [35](#chapter-35), and [41](#chapter-41) | Define the user job and baseline, set value and safety gates, measure cost per accepted outcome, and choose the right interaction model. |
| Designer or researcher | [Chapters 2](#chapter-02), [5](#chapter-05), [13](#chapter-13), [19](#chapter-19), [26-27](#chapter-26), and [41](#chapter-41) | Design understandable states, evidence, approvals, interruption, recovery, accessibility, consent, and justified trust. |
| TPM or program manager | [Chapters 14-20](#chapter-14), [27-31](#chapter-27), [35](#chapter-35), and [42](#chapter-42) | Coordinate dependencies, owners, evidence gates, rollout, rollback, incidents, and production-readiness decisions. |
| Engineering leader | [Chapters 4](#chapter-04), [17](#chapter-17), [19](#chapter-19), [24](#chapter-24), and [28-42](#chapter-28) | Set architecture and operating standards, compare complexity with simpler baselines, fund reliability work, and own stop conditions. |
| COO or CEO | [Chapters 1](#chapter-01), [19](#chapter-19), [27-28](#chapter-27), [33-35](#chapter-33), [41](#chapter-41), and [42](#chapter-42) | Decide strategic fit, accountability, operating model, unit economics, acceptable risk, user value, and launch or stop criteria. |
| Ethics or governance officer | [Chapters 19-21](#chapter-19), [24](#chapter-24), [26-27](#chapter-26), [40-42](#chapter-40) | Review evidence quality, affected parties, privacy, accessibility, human control, residual risk, escalation, and accountable approval. |

## Work from one shared decision packet

Different roles should not maintain separate versions of the truth. For each material capability,
keep one reviewable packet with:

1. the user job, affected people, baseline, and intended value;
2. the architecture, data and authority boundaries, model and tool choices, and alternatives;
3. quality, safety, security, latency, cost, energy, accessibility, and reliability thresholds;
4. evaluation, fault, adversarial, usability, and recovery evidence;
5. named owners, residual risks, rollout stages, monitoring, rollback, and stop conditions.

The packet changes as evidence changes. A title, senior role, model score, or product announcement
cannot replace a failed gate.

## Read the system as a connected journey

Follow one request rather than memorizing a list of components:

1. **Bound the job:** Chapters 1-8 establish the task, model proposal, tools, and runtime.
2. **Bound the evidence:** Chapters 9-13 distinguish context, retrieval, memory, and observation.
3. **Bound the execution:** Chapters 14-18 explain workflow, durable state, collaboration,
   and versioned protocol boundaries.
4. **Prove the result:** Chapters 19-23 test both the outcome and observable path.
5. **Prove the authority:** Chapters 24-27 check identity, permissions, approval, and risk.
6. **Operate and change it:** Chapters 28-40 add reliability, telemetry, delivery, economics,
   isolation, and controlled improvement.
7. **Make it understandable:** Chapters 41-42 connect product experience and platform choices
   to the same evidence and authority contracts.

Use the Northstar offline companion in the source repository after learning the first
runtime. It connects a small selection of these boundaries with synthetic data and
standard-library Python. Run a success case, then a denied proposal and a crash/recovery
case. It is not a complete enterprise implementation: that limitation is part of the lesson.

## Interpret claims before relying on them

Look for whether a statement is a durable principle, a versioned standard, a measured study,
a vendor report, or a synthetic teaching example. Do not interpret synthetic timing or
quality numbers as provider benchmarks. Do not combine protocol examples from different
revisions into one client.

Appendix E explains source freshness and compatibility records. Some historical product
checks date from September 2026; the current editorial revision does not turn them into
current deployment evidence. Before selecting a provider, region, identity mode, or SDK,
record its version and verify the behavior your workload actually requires.