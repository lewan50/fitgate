# FitGate — Design specification (v1, frozen 2026-11-30)

Status: approved design, implementation not started. The submission documents in this
folder were written against this file. Re-verify every claim here against the code
before the Devpost submission is finalised.

Working name: **FitGate**. Rename freely; it appears in the docs and must stay consistent.

---

## 1. Problem

Early-stage founders spend real hours deciding which grants, hackathons, calls and
accelerator programmes are worth applying to. Each listing needs the same small set of
facts pulled out of long prose (who may apply, minimum age, enrolment, team size, region
restrictions, deadline, entry cost), then compared against the founder's own situation.

The boring part is not reading. It is the risk of deciding on a misread line. "Open to
students worldwide" and "must be enrolled in a French higher-education institution" can
sit three paragraphs apart, and a skimming founder merges them into one wrong conclusion.

FitGate automates the extraction, refuses to state anything it cannot point at, and hands
the decision to a human.

## 2. Challenge requirement traceability

| Requirement | How this design satisfies it |
|---|---|
| Automate one identified founder task | Fact extraction and eligibility screening of a single opportunity listing |
| At least one human checkpoint | `AWAITING_HUMAN` is a required state. The rules engine cannot run before the human confirms the evidence, and nothing is written to the shortlist until they finalise |
| Show reasoning and sources | Every field carries the verbatim quote and chunk id it came from; quote anchoring is enforced in code, not asked for in a prompt |
| Equal Access AI Policy | One free-access provider on its unbilled free tier, no paid plan or credits, keys never shipped, per-run token budget documented |

## 3. Scope

In scope:
- One URL in, one reviewed verdict out.
- Verdict written to a local JSONL shortlist with a full audit record.
- Manual paste fallback when fetching fails.
- A founder profile in YAML, no personal documents.

Out of scope, deliberately (each one is a spec creep risk, not a limitation to apologise for):
- Batch or feed discovery across many listings.
- Auto-submitting applications, sending emails, or any external write.
- CV or LinkedIn parsing.
- Accounts, hosting, multi-user, database server.

## 4. Architecture

Linear pipeline, five stages, one state machine. No agent framework.

```
URL or pasted text
   -> fetch        (Jina Reader, fallback direct HTTP, fallback manual paste)
   -> chunk        (numbered chunks, heading preserved)
   -> extract      (LLM call 1, JSON schema, one quote + chunk_id per field)
   -> anchor       (deterministic substring verification -> verified | unverified | not_found)
   -> AWAITING_HUMAN (review UI: confirm / mark wrong / edit value)
   -> rules        (deterministic gates and scores over confirmed fields only)
   -> narrate      (LLM call 2, over the facts table only, never over the page)
   -> FINALIZED    (append shortlist record + run trace)
```

### 4.1 Why quote anchoring is the core of the design

The LLM is asked to return, for every field, the exact sentence it read the value from.
The program then normalises both the returned quote and the referenced chunk, and checks
whether the quote is actually inside that chunk:

- casefold
- collapse all runs of whitespace to one space
- strip markdown emphasis markers, non-breaking spaces
- normalise unicode dashes to `-` and curly quotes to straight

Match -> field status `verified`. No match -> `unverified`, value withheld from the rules
engine and shown to the human in red. `NOT_FOUND` returned by the model -> `not_found`.

Consequence: a fabricated requirement cannot reach the verdict, because there is no text
for it to match against. This is the single claim the demo should spend time on, and it is
checkable in about twenty lines of `app/anchor.py`.

### 4.2 Why narration is a second call over the facts table

Call 1 sees the whole page. Call 2 sees only the confirmed fields and the gate results.
Hallucination risk drops to near zero at the stage where prose is generated, because the
model no longer has raw source text to improvise over. It also makes the narration
reproducible: same confirmed facts, same verdict explanation.

## 5. Components

| File | Responsibility | Depends on |
|---|---|---|
| `app/fetch.py` | Page to markdown. Jina Reader primary, `httpx` + `beautifulsoup4` fallback, 30s timeout, raw cache in `data/raw/{sha1}.md` | nothing |
| `app/chunk.py` | Markdown to numbered chunks, target 700-900 tokens, keeps heading | nothing |
| `app/llm.py` | Provider router, currently one provider: `google-genai` client, model order and thinking budget from config, retry, latency and token accounting | `config.py` |
| `app/extract.py` | Call 1: chunks + profile criteria to the field JSON | `llm.py`, `schemas.py` |
| `app/anchor.py` | Quote verification and field status | `schemas.py` |
| `app/profile.py` | Load and validate `profile.yaml` | `pydantic` |
| `app/rules.py` | Hard gates, weighted score, verdict. Pure functions, no LLM, no I/O | `schemas.py` |
| `app/narrate.py` | Call 2: rationale, risks, counter-argument | `llm.py` |
| `app/store.py` | `data/shortlist.jsonl`, `data/runs.jsonl` | stdlib |
| `app/state.py` | The state machine and its allowed transitions | stdlib |
| `app/web.py` | FastAPI routes, Jinja review page, shortlist page | everything above |
| `app/schemas.py` | Pydantic models for fields, verdict, run record | `pydantic` |

`rules.py` importing nothing but its own types is the point: a judge can read the scoring
logic without touching a model.

## 6. Frozen data shapes

### 6.1 Extracted field

```json
{
  "name": "eligibility_age_min",
  "value": 18,
  "quote": "Participants must be at least 18 years old",
  "chunk_id": 4,
  "confidence": 0.86,
  "status": "verified"
}
```

`status` is assigned by the program, never by the model.

### 6.2 Field names (exactly these)

```
title, organizer, deadline_utc, prize, eligibility_age_min, eligibility_enrollment,
eligibility_team_size, eligibility_region, participation_mode, domain_focus,
application_url, entry_cost, other_hard_requirements
```

Twelve fields. The prompt forbids inventing others. `other_hard_requirements` is a list of
`{value, quote, chunk_id}` objects so unstructured rules still get anchored.

### 6.3 Profile (`profile.example.yaml`, committed as the default)

```yaml
identity:
  age_band: "18-24"
  education_status: enrolled
  country_of_residence: PH
  team_size: 3
capacity:
  hours_per_week: 12
  stack: [python, javascript, unity]
  domains: [games, edtech, climate]
preferences:
  accepts_online_only: true
  travel_budget_eur: 0
  wants_prize_money: true
  lead_time_days: 7
```

No name, no email, no contact details, and nothing read from a real CV. This is the file
judges run with. `lead_time_days` belongs to the profile rather than `config.py`, because it is
a property of the founder's situation: a team that can mobilise in three days and a team that
needs three weeks should get different verdicts on the same listing.

### 6.4 Verdict

```json
{
  "decision": "CONSIDER",
  "score": 61,
  "hard_gates_failed": [],
  "hard_gates_warned": ["deadline_within_lead_time"],
  "reasons": [
    {"gate": "eligibility_enrollment", "outcome": "pass",
     "field": "eligibility_enrollment", "quote_chunk_id": 4}
  ]
}
```

Every reason names the field it was computed from.

## 7. Rules

### 7.1 Hard gates (fail any -> `BLOCKED`, score is not displayed as a recommendation)

| Gate | Fail condition | Warn condition |
|---|---|---|
| age | page minimum age above founder age band | age field `unverified` |
| enrolment | page requires enrolment and founder is not enrolled | field `unverified` or absent |
| region | founder country explicitly excluded or sanctioned | field absent |
| team size | founder team size outside page min/max | field absent |
| deadline | deadline already past | less than `lead_time_days` remaining |
| entry cost | none blocks on cost | cost above `travel_budget_eur` or non-zero with `wants_prize_money: false` |

`lead_time_days` comes from `profile.preferences`, defaulting to 7.

### 7.2 Score (only computed when no hard gate failed)

| Dimension | Weight | Computed from |
|---|---|---|
| Domain fit | 35 | intersection of `profile.capacity.domains` and `domain_focus` |
| Capability fit | 25 | intersection of `profile.capacity.stack` and the listing's stated needs |
| Logistics fit | 20 | `participation_mode` vs `accepts_online_only`, deadline slack, team size headroom |
| Value fit | 20 | `prize` present and non-zero vs `wants_prize_money`, entry cost |

Bands: `>=70 STRONG_FIT`, `45-69 CONSIDER`, `<45 WEAK_FIT`, hard gate failure `BLOCKED`.

Matching is set intersection over normalised tags, with a small synonym map in
`app/taxonomy.py` (`ml` -> `ai`, `gamedev` -> `games`, `sustainability` -> `climate`).
Deterministic and unit-testable, which is why the tags in the profile are a closed list.

### 7.3 Unverified fields cannot silently pass

A field that is `unverified` makes its gate `WARN`, never `PASS`. `WARN` alone does not
block, but it appears in the verdict reasons as `unconfirmed: <field>`, so a listing with
three unconfirmed fields visibly cannot present itself as a clean STRONG_FIT.

## 8. Providers and config

One provider, model order in `config.py`, ids read from `.env` and never hardcoded:

```
gemini   (all inference)   GEMINI_API_KEY
  1. gemini-4-hydrogen        primary, reasoning model
  2. gemini-3.5-flash-lite    fallback, separate per-model rate limit
```

Rules:
- A 429 or per-model quota response retries once on the fallback model and sets `failover: true`. It is logged, never hidden.
- `data/runs.jsonl` records provider used, model id, thinking budget, latency, token counts, and whether failover happened. This file is the evidence behind the AI Disclosure Statement.
- If both models are spent, the run stops with an explicit message. No silent fallback to a paid model, and no fake result.
- If the day's free quota is exhausted, the UI offers manual fact entry so the reviewer workflow can still be demonstrated. The screen is labelled `manual input, no model called`.
- The router stays generic over a provider list, so a second free provider could be reinstated by editing `.env` alone.

Rejected providers, with reasons that belong in the submission rather than in a footnote:
- **OpenRouter and Groq** were the original failover pair and were dropped so a judge reproduces the
  app with one free key and one quota. The cost is losing cross-provider resilience, recorded in
  `RESPONSIBLE_AI.md`.
- **Hugging Face Inference** was never adopted: the unauthenticated free endpoint is rate-limited and
  does not guarantee a specific model, which makes runs irreproducible.

## 9. Error handling

| Failure | Behaviour |
|---|---|
| Jina Reader error or timeout | Direct `httpx` fetch with a desktop User-Agent and `certifi`; if that also fails, the paste box is shown |
| Model returns invalid JSON | One repair retry with the parse error appended. Second failure stops the run and reports which provider and model |
| Quote does not anchor | Field marked `unverified`, withheld from scoring, listed at the top of the review UI |
| Model omits a field | `not_found`, not defaulted |
| Both models rate limited | Clear banner, remaining quota wait time if the header gives it, manual entry path |
| Profile file missing | Refuses to run rather than screening against an empty profile |

Nothing in the error paths substitutes a guess for a missing fact.

## 10. Testing

No test touches the network or a real key. A `FakeProvider` returns fixture JSON.

- `test_anchor.py` — exact match, whitespace collapse, curly-quote and en-dash
  normalisation, markdown emphasis stripped, a fabricated quote must fail, a paraphrase
  must fail. The two negative cases are the requirement, not an edge case.
- `test_rules.py` — truth table over the six gates: underage, not enrolled, excluded
  region, team too large, deadline past, deadline in 5 days, paid entry. Includes the
  rule that `unverified` yields `WARN` and never `PASS`.
- `test_extract.py` — schema acceptance with `FakeProvider`, invalid-JSON repair path,
  missing field becoming `not_found`.
- `test_state.py` — the illegal transition `ANCHORED -> FINALIZED` must raise. This is the
  proof that the checkpoint cannot be skipped, and it should be shown in the demo.
- `test_store.py` — shortlist record contains provider, model, chunk ids, and human decisions.

Fixtures in `tests/fixtures/`: `devpost_like.md`, `eu_grant_like.md`,
`no_eligibility_section.md` (the adversarial one; it should produce many `not_found` fields
and a verdict that says so rather than a confident score).

Platform note for this machine: Windows Python writes to a cp1252 console, so any script
that prints extracted page text must call `sys.stdout.reconfigure(encoding="utf-8",
errors="replace")`, and `pyproject.toml` should not assume UTF-8 stdout in `python -c`
one-liners. Direct HTTPS from curl on this host can fail with an schannel untrusted-root
error, which is a second reason Jina Reader is the primary fetch path.

## 11. Known risks

| Risk | Mitigation |
|---|---|
| Free-tier quota exhausted during the live demo | Run the demo the morning of recording, keep a manual-entry path, record a backup take |
| A listing that renders client-side only | Manual paste fallback, plus the cache means a page fetched once can be re-screened offline |
| Model invents quotes that almost match | Anchoring is exact-substring after normalisation, so near-misses fail |
| Reviewer rubber-stamps evidence | Unverified fields are surfaced first and gate scoring cannot use them; the UI requires a decision per flagged field before Finalise is enabled |
| Score looks arbitrary | Every weight is in `rules.py`, and the review UI shows the arithmetic for the score it just computed |
