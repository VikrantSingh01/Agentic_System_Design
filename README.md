# Building Agentic Systems

**From First Principles to Production**

**Author:** Vikrant Singh, Microsoft

<a href="book/building-agentic-systems.pdf"><img src="book/building-agentic-systems-cover.png" alt="Building Agentic Systems book cover" width="420"></a>

A beginner-to-production guide for designing, building, evaluating, securing, deploying, and operating agentic systems.

**Read the book:** [Web edition](https://vikrantsingh01.github.io/Agentic_System_Design/) | [PDF edition](book/building-agentic-systems.pdf) | [Interactive interview guide](https://vikrantsingh01.github.io/Agentic_System_Design/agentic-system-design-interviews.html)

The project teaches durable, vendor-neutral engineering principles first. Runnable examples live in each chapter's **Build it in Python** section. The [Northstar offline companion](case-study/northstar/README.md) connects retrieval, policy, approval, durable state, and recovery in one executable reference. Microsoft technologies are introduced through Python SDK candidates and architecture mappings whose support and deployment fitness require dated verification.

**Evidence and compatibility:** the [maintenance appendix](back-matter/appendix-e-standards-and-evidence-maintenance.md)
separates durable design rules, current protocol revisions, synthetic exercises, and historical
product claims. A recent editorial pass does not mean every vendor claim has been reverified.

## Choose your path

You do not need to read every chapter before building something useful.

| Your goal | Start here | Then read |
|---|---|---|
| Learn from the beginning | [Module 1](modules/01-from-zero-to-agents/README.md) | Continue through the modules in order. |
| Prepare for agentic system design interviews | [Interactive HTML guide](docs/agentic-system-design-interviews.html) | Practice eleven student-friendly designs, then use the [Markdown source](back-matter/appendix-d-agentic-system-design-interviews.md) and linked chapters for deeper study. |
| Build a small controlled agent | [Module 1](modules/01-from-zero-to-agents/README.md) | [Module 2](modules/02-smallest-useful-agent/README.md), then [Module 5](modules/05-evaluation-improvement/README.md) and [Module 6](modules/06-security-safety-governance/README.md). |
| Add retrieval or memory | [Module 3](modules/03-context-knowledge-memory/README.md) | Return to Modules 1 and 2 for any unfamiliar foundations. |
| Prepare a system for production | [Module 7](modules/07-production-architecture-operations/README.md) | [Module 8](modules/08-scale-economics-lifecycle/README.md). Read Modules 5 and 6 before launch. |
| Engineer a hybrid device, edge, and cloud system | [Module 9](modules/09-hybrid-ai-systems-engineering/README.md) | Use Chapters 36-41 for routing, performance, testing, tools, security, and product experience. |
| Map the design to Microsoft services | [Module 10](modules/10-microsoft-synthesis-capstone/README.md) | Use Chapter 42 after the relevant vendor-neutral design chapters. |

## Role-based reading paths

Choose the chapters that match your work. These are focused routes, not requirements to read the whole book.

| Role | Focused path |
|---|---|
| Students | Start with [Module 1](modules/01-from-zero-to-agents/README.md), Chapters 1-4, then build the bounded agent in [Module 2](modules/02-smallest-useful-agent/README.md), Chapters 5-8. Add Chapter 19 for quality and Chapter 24 for threat modeling. |
| Teachers | Use [Module 1](modules/01-from-zero-to-agents/README.md), Chapters 1-4, for foundations; Chapters 19-20 for measurable assignments; Chapter 27 for governance discussion; and Chapter 41 for user-centered projects. |
| Engineers | Focus on Chapters 4, 7-8, and 14-18, then use [Module 7](modules/07-production-architecture-operations/README.md), [Module 8](modules/08-scale-economics-lifecycle/README.md), and [Module 9](modules/09-hybrid-ai-systems-engineering/README.md) for architecture, operations, scale, and hybrid systems. |
| Testers | Read [Module 5](modules/05-evaluation-improvement/README.md), Chapters 19-23, then Chapters 29, 38, and 40 for reliability, fault tolerance, and security assurance. |
| Security | Read [Module 6](modules/06-security-safety-governance/README.md), Chapters 24-27, with Chapters 16, 18, 29-30, and 40 for durable execution, protocol boundaries, operations, and secure hybrid design. |
| Product | Use [Module 5](modules/05-evaluation-improvement/README.md), Chapters 19 and 23, with Chapters 1, 4, 27, 33, 35, and 41 for product fit, governance, economics, iteration, and user experience. Use [Module 10](modules/10-microsoft-synthesis-capstone/README.md), Chapter 42, for Microsoft implementation choices. |
| Design | Use [Module 9](modules/09-hybrid-ai-systems-engineering/README.md), Chapter 41, with Chapters 2, 5, 13, 19, and 26-27 for interaction loops, structured communication, multimodal access, success measures, privacy, oversight, and agent UX. |
| TPM | Read [Module 4](modules/04-reasoning-workflows-collaboration/README.md), Chapters 14-18, then Chapters 19-20, 27-31, 35, and 42 for planning, evidence, delivery, operations, change, and readiness reviews. |
| Engineering leaders | Use [Module 7](modules/07-production-architecture-operations/README.md) and [Module 8](modules/08-scale-economics-lifecycle/README.md), Chapters 28-35, with Chapters 4, 17, 19, and 24. Add Chapters 36, 38, and 40-42 for hybrid routing, resilience, security, experience, and platform synthesis. |
| COO/CEO | Focus on [Module 8](modules/08-scale-economics-lifecycle/README.md), Chapters 33-35, and [Module 10](modules/10-microsoft-synthesis-capstone/README.md), Chapter 42, with Chapters 1, 19, 27-28, and 41 for strategic fit, value, accountability, operating risk, and user trust. |
| Ethics/Governance | Read [Module 6](modules/06-security-safety-governance/README.md), Chapters 24 and 26-27, with Chapters 19-21, 40-41, and [Module 10](modules/10-microsoft-synthesis-capstone/README.md), Chapter 42, for measurement, privacy, responsible governance, human control, and evidence-based platform review. |

## What to expect in a chapter

Each chapter follows the same learning rhythm:

1. Start with a concrete problem and a plain-language explanation.
2. Use diagrams and vocabulary to build a shared mental model.
3. Study the mechanism, tradeoffs, and a Python example.
4. Test a failure or misuse case with synthetic offline data.
5. Apply evaluation, security, and production checks.
6. Finish with review questions and a design exercise.

If a chapter feels too advanced, read its **First pass**, **Picture the idea**, and
**Vocabulary** sections first. Return to the engineering sections when you need implementation
detail.

## Learning path

The material is organized as 42 chapters across ten modules:

1. [From Zero to Agents](modules/01-from-zero-to-agents/README.md), Chapters 1-4
2. [Build the Smallest Useful Agent](modules/02-smallest-useful-agent/README.md), Chapters 5-8
3. [Context, Knowledge, and Memory](modules/03-context-knowledge-memory/README.md), Chapters 9-13
4. [Reasoning, Workflows, and Collaboration](modules/04-reasoning-workflows-collaboration/README.md), Chapters 14-18
5. [Evaluation and Improvement](modules/05-evaluation-improvement/README.md), Chapters 19-23
6. [Security, Safety, and Governance](modules/06-security-safety-governance/README.md), Chapters 24-27
7. [Production Architecture and Operations](modules/07-production-architecture-operations/README.md), Chapters 28-32
8. [Scale, Economics, and Lifecycle](modules/08-scale-economics-lifecycle/README.md), Chapters 33-35
9. [Hybrid AI Systems Engineering](modules/09-hybrid-ai-systems-engineering/README.md), Chapters 36-41
10. [Microsoft Synthesis and Capstone](modules/10-microsoft-synthesis-capstone/README.md), Chapter 42

## Recurring case study

**Northstar Research Assistant** begins as a transparent agent loop and grows into a design
for an enterprise system that searches approved sources, creates cited reports, acts under
delegated user identity, requests approval for consequential actions, resumes long-running
work, and supports multiple tenants and regions. The [architecture contract](case-study/northstar/architecture-contract.md)
defines the broad requirements. The [offline companion](case-study/northstar/README.md)
implements a deliberately smaller, synthetic vertical slice: it is executable teaching code,
not a production service or evidence that every architectural requirement is implemented.

## Repository map

Reader and source content:

- `front-matter/`: reader guidance included in the PDF and web editions
- `back-matter/`: production rollout, evaluation/test, security review, interview, and evidence-maintenance appendices
- `modules/`: 42 chapters across ten modules, with exercises and local asset manifests
- `case-study/northstar/`: architecture and requirements contract for the Northstar case study
- `visuals/agent-system-journey/`: offline interactive journey through an agent system
- `research/dossiers/`: authoritative research-agent evidence outputs
- `research/source-ledger.csv`: approved claims and source freshness

Project coordination and quality records:

- `coordination/contracts/`: frozen authoring and architecture contracts
- `coordination/agents/research-briefs/`: short R1-R9 research assignments
- `coordination/dependency-graph.yml`: multi-agent stages and join gates
- `reviews/`: editorial and publication-quality review records

Tooling and generated publications:

- `scripts/`: validation and book-build tools
- `tests/`: repository contract tests
- `book/`: generated PDF edition; do not edit directly
- `docs/`: generated GitHub Pages edition; do not edit directly
- `build/`: ignored intermediate build files

## Current status

All 42 chapters are present. The repository validator checks the module structure, required
teaching sections, diagrams, and research briefs. Editorial review, companion assets, and
source-freshness work continue in small, independently reviewed changes.

The November revision deepens production and evaluation examples, distinguishes MCP protocol
revisions and extensions, and connects the book to the executable offline Northstar companion.
Synthetic example results illustrate mechanics, not measured provider performance. Dated
Microsoft mappings remain candidates until their current deployment tests and source checks pass.

## Validate locally

```powershell
python scripts/validate_repository.py
python -m unittest discover -s tests -v
python visuals\agent-system-journey\tests\check_asset_offline.py
```

## Run the connected offline example

From the repository root, with Python 3.11 or newer:

```powershell
python case-study\northstar\reference.py demo --state-dir .northstar-demo
```

The demo shows an authorized synthetic report, an injection-induced denied proposal,
rejected/expired approvals, and worker restart after a committed effect. Recovery
reconciles the independent destination receipt and creates one effect for that task.
The local SQLite files remain in `.northstar-demo/` for inspection and are ignored by
Git. See the [companion guide](case-study/northstar/README.md) for state diagrams,
limitations, test commands, and targeted cleanup. The model adapter is deterministic;
this is an executable boundary reference, not an autonomous research product.

## Build the book

The same source produces the PDF and the static GitHub Pages edition:

```powershell
npm install
npm run setup:book-browser
npm run build:book
```

The build writes `book/building-agentic-systems.pdf`, `docs/index.html`, and the standalone
`docs/agentic-system-design-interviews.html`. To rebuild only the interview guide, run:

```powershell
npm run build:interview-guide
```

The book build verifies
the chapter sequence, renders all Mermaid diagrams, rejects diagram errors, and validates
the PDF page count and metadata. The PDF includes an expandable side-panel table of contents
with links to the reader guide, every module, and every chapter. Supporting viewers open the
document-outline pane by default; readers can show or hide it with the viewer's contents control.
The printed contents lists verified page numbers for every module, chapter, appendix, glossary,
and reference section. The glossary is generated from chapter vocabulary, and the global
bibliography is generated from the approved source ledger so these views cannot drift manually.

The web edition preserves chapter outlines and previous/next navigation, scopes heading
anchors to their chapter, and numbers diagrams with accessible full-size controls.
Open a diagram with its button; use `+`/`-` to zoom, `0` to reset, and Escape to
close and return focus. The system-journey animation is copied locally for offline use.
The companion guide, code, architecture contract, and tests are bundled locally with the
web edition for offline access and downloads. These usability checks do not certify PDF accessibility
or screen-reader reading order.

The build also writes `book/building-agentic-systems-offline.zip` using the existing
Python standard library (Python must be on PATH, or set `PYTHON` to its executable).
Extract the **whole archive**, preserving its `book/` and `docs/` folders. Open
`docs/index.html` for the offline reader or `book/building-agentic-systems.pdf` for
the PDF. PDF companion/animation links use relative paths to the extracted `docs/`
folder, not the author's machine. Some PDF viewers block local-file navigation;
open the bundled web reader directly in that case. A standalone PDF does not contain
the downloadable code or animation.

See [CONTRIBUTING.md](CONTRIBUTING.md) before authoring or reviewing content.