# FitGate

An AI agent that reads grant and hackathon listings for early-stage founders and refuses to
claim anything it cannot quote. Built for the HETIC founder-agent challenge, running only on
free-access models.

**Status:** design and submission documentation complete, implementation in progress.
The build brief in [`prompts/APPLET_BUILDER_PROMPT.md`](prompts/APPLET_BUILDER_PROMPT.md) is the
source of task order and acceptance checks.

## What it does

One listing URL in. The agent renders the page, extracts twelve structured eligibility and
logistics fields, and requires each one to carry the verbatim sentence it came from. Every quote
is then checked in code as an exact normalised substring of the source text. A value with no
matching sentence is **withheld and shown as unverified** — never defaulted, never paraphrased
into existence.

A human confirms, corrects, or supplies the evidence **before the verdict is computed**. Only then
does a deterministic rules engine apply six eligibility gates and a four-dimension weighted score.
A second model call writes the rationale, and it receives only the confirmed facts table, not the
page. The result lands in a local JSONL shortlist with a full audit trace.

It never submits an application, sends an email, or acts outside your machine.

## Why the checkpoint sits before the verdict

If a person reviews a finished score, they are reviewing the model's conclusion, which is anchored
to whatever the model believed. Instead they rule on evidence: quote, source chunk, status. The
state machine makes skipping that step illegal, and `tests/test_state.py` contains
`test_checkpoint_cannot_be_skipped` to prove it.

## Challenge requirement mapping

| Requirement | Where it is satisfied |
|---|---|
| Automate one founder task | Opportunity eligibility screening, one URL per run |
| Human checkpoint before any decision | `AWAITING_HUMAN` state precedes the rules engine |
| Show reasoning and sources | Quote anchoring enforced in code, reasons name their field |
| Equal Access AI Policy | Google AI Studio free tier only, no billing account linked; no paid plan, no credits |

## Documentation

| Document | Purpose |
|---|---|
| [`docs/DESIGN_SPEC.md`](docs/DESIGN_SPEC.md) | Architecture, frozen schemas, rules, error handling, testing |
| [`docs/AI_DISCLOSURE.md`](docs/AI_DISCLOSURE.md) | Every model, provider and tool, its plan, tokens and calls per run |
| [`docs/TIME_SAVED_REPORT.md`](docs/TIME_SAVED_REPORT.md) | The task before and after, with the measurement method |
| [`docs/HUMAN_JUDGMENT.md`](docs/HUMAN_JUDGMENT.md) | What the agent does, what the human decides, why |
| [`docs/RESPONSIBLE_AI.md`](docs/RESPONSIBLE_AI.md) | Data, privacy, GDPR posture, bias, failure cases |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Diagrams (Mermaid) and the Excalidraw layout |
| [`docs/DEMO_VIDEO_SCRIPT.md`](docs/DEMO_VIDEO_SCRIPT.md) | Timed shot list for the 3-minute demo |
| [`docs/DEVPOST_PROJECT_PAGE.md`](docs/DEVPOST_PROJECT_PAGE.md) | Submission page copy |
| [`docs/BASELINE_MEASUREMENT_LOG.csv`](docs/BASELINE_MEASUREMENT_LOG.csv) | Raw before/after timing log |
| [`prompts/APPLET_BUILDER_PROMPT.md`](prompts/APPLET_BUILDER_PROMPT.md) | Executable build brief for a coding agent with repo access |
| [`prompts/GEMINI_BUILD_PROMPTS.md`](prompts/GEMINI_BUILD_PROMPTS.md) | The same plan as M0-M6 paste blocks for a Google AI Studio chat |

## Planned stack

Python 3.11, FastAPI, Jinja2, pydantic v2, httpx, beautifulsoup4, pytest. One process, local
JSONL storage, no agent framework, no database server, no vector store.

## Roadmap to a running app

```bash
git clone https://github.com/lewan50/fitgate.git
cd fitgate
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env            # add your own free AI Studio key; manual-entry mode needs none
cp profile.example.yaml profile.yaml
pytest                          # offline: no keys, no network
uvicorn app.web:app --reload
```

These commands describe the target layout from the design spec. Until `app/` exists they will
fail at `pip install -e .`; `README.md` is updated as each milestone lands.

## Honest limitations

Only works on listings that state their rules in text. Twelve fixed fields. Non-English pages
extract weaker, which biases scores against poorly documented organisers. The fit score is a
rubric, not a truth. Free-tier quotas are finite and their published limits move.

## License and authorship

Team of students, 2026. AI-assisted design and documentation, declared in
[`docs/AI_DISCLOSURE.md`](docs/AI_DISCLOSURE.md). No API keys or credentials are committed here or
in any recorded media.
