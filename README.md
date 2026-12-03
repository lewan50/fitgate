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

## Two build prompts, one source of truth

The repo carries the plan twice on purpose: once as a brief for an agent that can read the repo and
run commands, once as paste blocks for a chat window that can do neither. Only one of them is the
spec.

**Edit `prompts/APPLET_BUILDER_PROMPT.md` first. Commit that change on its own. Then regenerate the
affected milestone block in `prompts/GEMINI_BUILD_PROMPTS.md` from the edited brief — rewrite the
whole fenced block, never patch a sentence.** The chat file is a rendering. If it disagrees with the
brief, the brief is right and the chat file is the bug, and a design decision made only in the chat
file did not happen.

Why this matters more than it sounds: the two files must agree on the frozen schemas, the
exact-substring anchoring rule, and the single-provider config, because if they drift the two build
routes produce two different apps and the one you demoed is not the one documented. Run the sync
guard after any change that touches both:

```bash
python scripts/check_prompt_sync.py
```

It compares the extraction and narration prompts line-for-line across the two files and fails if the
chat file names a config variable that `.env.example` does not declare. The guard lives in `scripts/`
rather than inside either document, because a checker whose own literals sit in a file it greps ends
up matching itself.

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

## Configuration values

`.env` holds thirteen variables. **Exactly one is a credential.** AI Studio's Build-mode environment
form labels every field "Secret value" because that is how it injects variables, which reads as
though the whole list were sensitive. It is not — the table is the authoritative classification, and
`.env.example` carries the same split in its comments.

| Variable | Value | Secret? | Purpose |
|---|---|---|---|
| `GEMINI_API_KEY` | *(yours)* | **yes** | Authenticates inference calls |
| `GEMINI_MODEL` | `gemini-4-hydrogen` | no | Primary extraction and narration model |
| `GEMINI_FALLBACK_MODEL` | `gemini-3.5-flash-lite` | no | Retried once on a 429 or per-model quota error |
| `GEMINI_EXTRACTION_THINKING_BUDGET` | `0` | no | Stops a reasoning model spending thinking tokens on extraction |
| `GEMINI_NARRATION_THINKING_BUDGET` | `default` | no | Keeps reasoning for the rationale, where it earns its latency |
| `LLM_ORDER` | `gemini` | no | Provider list; single provider by design |
| `LLM_TIMEOUT_SECONDS` | `60` | no | Per-call model timeout |
| `LLM_JSON_REPAIR_RETRIES` | `1` | no | One retry when the model returns invalid JSON |
| `JINA_READER_BASE` | `https://r.jina.ai` | no | Page-to-markdown endpoint |
| `FETCH_TIMEOUT_SECONDS` | `30` | no | Page fetch timeout |
| `CHUNK_TARGET_TOKENS` | `800` | no | Chunk size target fed to the extractor |
| `PROFILE_PATH` | `profile.yaml` | no | Which founder profile to screen against |
| `DATA_DIR` | `data` | no | Where `shortlist.jsonl` and `runs.jsonl` are written |

Three handling rules that follow from that split:

- **The key goes in a credentials store, never in a prompt.** In AI Studio Build mode, paste it into
  the environment/settings field it flags as saved credentials. Putting it in the chat transcript
  stores it as conversation text, which is the failure mode the challenge rules about published
  secrets are aiming at.
- **Twelve non-secret defaults are safe to commit.** That is what `.env.example` is for, and it is
  deliberate: a judge should be able to see the exact configuration a run used without asking.
- **A hosted app spends your quota.** With one provider and per-model limits, every screening a
  visitor triggers burns your daily allowance. The repository and your own free key are the primary
  test route for judges; a deployed instance is a convenience, not the deliverable that has to carry
  reproducibility.

`GEMINI_API_KEY` is the only value that must never appear in the repository, the demo video, the
diagrams or the run traces. `.env` is gitignored; `data/runs.jsonl` records provider, model and
token counts but never the key.

## Honest limitations

Only works on listings that state their rules in text. Twelve fixed fields. Non-English pages
extract weaker, which biases scores against poorly documented organisers. The fit score is a
rubric, not a truth. Free-tier quotas are finite and their published limits move.

## License and authorship

Team of students, 2026. AI-assisted design and documentation, declared in
[`docs/AI_DISCLOSURE.md`](docs/AI_DISCLOSURE.md). No API keys or credentials are committed here or
in any recorded media.
