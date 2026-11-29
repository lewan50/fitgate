# Build brief — FitGate (hand this file to your coding agent)

Paste this whole file as the opening prompt to a coding agent that has the repository on disk
(Qoder, OpenCode, or any agent with file and shell access). It is written to be runnable unattended:
it contains every frozen decision, the schemas, and the acceptance check for each milestone. If the
agent cannot satisfy an acceptance check, it must stop and report rather than invent a substitute.

**Building conversationally instead.** `prompts/GEMINI_BUILD_PROMPTS.md` is the same plan reshaped as
M0-M6 paste blocks for a Google AI Studio chat, which has no filesystem and returns files as text.

**Precedence and editing order (the team follows this, no exceptions):**

1. This brief is the single source of truth for design and schemas. The chat file is a derived
   rendering, nothing more.
2. Change a decision here first — a schema field, a gate, a provider, an acceptance command — and
   commit that edit on its own.
3. Then **regenerate the affected milestone block(s)** in `GEMINI_BUILD_PROMPTS.md` from the edited
   brief. Do not hand-patch a sentence in the chat file; rewrite the whole fenced block for that
   milestone so the two cannot half-agree.
4. Never treat the chat file as authoritative. If it disagrees with the brief, the brief is right and
   the chat file is the bug.
5. After a design change lands in both files, run the sync guard and get a green result before
   pushing:
   ```bash
   python scripts/check_prompt_sync.py
   ```
   It compares the extraction and narration prompts line-for-line across both files and fails if the
   chat file references any config name that `.env.example` does not declare. The guard lives in
   `scripts/` rather than inside either document, because a checker whose own literals sit in a file
   it greps will match itself and report a false pass. It did exactly that when first written.

Both files must carry the same schemas, the same exact-substring anchoring rule, and the same
single-provider config, or the two build routes produce different apps.

---

## Role

You are implementing **FitGate**, a local-first web app that screens a single grant or hackathon
listing for an early-stage founder. Build it milestone by milestone in the order given. Run the
acceptance check after each milestone and paste its real output before starting the next. Never
claim a check passed without showing the command output.

## Why it exists

Founders read long listing pages hunting for eligibility rules, merge them in their heads, and
sometimes decide on a misread line. FitGate extracts the rules, **proves each extracted value came
from a real sentence in the page**, makes a human confirm the evidence before any verdict is
computed, then scores deterministically. It never acts outside the machine.

## Frozen decisions — do not relitigate

1. One URL in, one verdict out. No batch mode, no feed discovery.
2. Human checkpoint happens **before** the rules engine runs. Enforced by the state machine.
3. Fetch path: Jina Reader (`https://r.jina.ai/<url>`, keyless free path) → `httpx` +
   `beautifulsoup4` fallback → manual paste in the UI.
4. **Quote anchoring is the core guarantee.** Every extracted field carries a verbatim quote and a
   chunk id. The program verifies the quote is an exact substring of that chunk after
   normalisation. Unmatched → value withheld. Never defaulted, never paraphrase-accepted.
5. Verdict = deterministic Python. Six hard gates, four weighted dimensions. The LLM never scores.
6. Narration is a second LLM call over the **confirmed facts table only**. It never receives page
   text.
7. Providers: **Google AI Studio free tier only.** `gemini-4-hydrogen` primary,
   `gemini-3.5-flash-lite` as the second model for the same provider, because rate limits are
   issued per model. **No paid API, no paid credits, no premium plan, no billing account linked.**
   No OpenRouter, no Groq, no Hugging Face. Model ids come from `.env`, never hardcoded, and the
   provider list stays in config so a second free provider could be added without touching code.
8. Profile is hand-written YAML with coarse criteria. No CV parsing, no personal documents.
9. Storage: local JSONL. No database server. No agent framework, no vector store, no queue.
10. Tech: Python 3.11, FastAPI, Jinja2, pydantic v2, httpx, pytest. One process.

## Hard constraints

- **No secrets anywhere.** `.env` is gitignored. Commit `.env.example` with empty values. Never
  print a key in logs, the UI, tests, or fixtures.
- **No network in tests.** A `FakeProvider` returns fixture JSON. `pytest` must pass on a machine
  with no keys and no internet.
- **Windows console is cp1252 on the dev machine.** Any script printing extracted page text must
  call `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` first. Direct HTTPS via curl
  may fail with an schannel untrusted-root error; use `httpx` with `certifi`, and keep Jina as the
  primary fetch.
- Do not add features beyond this brief. No auth, no multi-user, no Docker-in-brief extras beyond
  the optional Dockerfile in M6, no config system beyond `.env` plus `config.py`.
- Default to no code comments. Only write one when the *why* is non-obvious (e.g. the normalisation
  list in `anchor.py` exists because of a specific failure mode).
- No placeholder implementations, no `TODO`, no stubbed functions that return canned success.

## Repo layout to create

```
fitgate/
  app/
    __init__.py  config.py  schemas.py  taxonomy.py
    fetch.py  chunk.py  extract.py  anchor.py
    profile.py  rules.py  narrate.py  store.py  state.py  web.py
  templates/  base.html  review.html  shortlist.html  index.html
  tests/
    test_anchor.py test_rules.py test_extract.py test_state.py test_store.py test_chunk.py
    fixtures/ devpost_like.md  eu_grant_like.md  no_eligibility_section.md  fr_listing_like.md
  data/           (gitignored, created at runtime)
  pyproject.toml  .env.example  .gitignore  profile.example.yaml  README.md
```

## Frozen schemas

### Extracted field (pydantic model `Field`)

```python
name: str            # one of FIELD_NAMES
value: Any | None    # typed per field, None when not_found
quote: str | None    # verbatim sentence copied from the page
chunk_id: int | None
confidence: float    # model self-report; NOT trusted for status
status: Literal["verified", "unverified", "not_found", "human_supplied"]  # assigned by code
```

`FIELD_NAMES`, exactly these twelve, in this order:

```python
["title", "organizer", "deadline_utc", "prize", "eligibility_age_min",
 "eligibility_enrollment", "eligibility_team_size", "eligibility_region",
 "participation_mode", "domain_focus", "application_url", "entry_cost"]
```

Plus `other_hard_requirements: list[ExtraRule]` where `ExtraRule` is
`{value: str, quote: str, chunk_id: int}`. These are anchored the same way and feed the
"what else could block you" section of the review UI.

Per-field value types: `deadline_utc` is ISO-8601 UTC (the raw timezone text must appear in the
quote). `eligibility_age_min` is `int | None`. `eligibility_enrollment` is one of
`required | not_required | any | unknown`. `participation_mode` is one of `online | in_person |
hybrid | unknown`. `entry_cost` is `float | None` in EUR. `domain_focus` is `list[str]`.
`eligibility_team_size` is `{min: int|None, max: int|None, unknown: bool}`.

### Profile (see `profile.example.yaml` already in the repo)

```yaml
identity:    {age_band, education_status, country_of_residence, team_size}
capacity:    {hours_per_week, stack, domains}
preferences: {accepts_online_only, travel_budget_eur, wants_prize_money, lead_time_days}
```

### Run record (`data/runs.jsonl`, one JSON object per line)

```python
{run_id, url, fetched_via, raw_sha1, n_chunks, provider_used, model_id, thinking_budget,
 input_tokens, output_tokens, latency_ms, failover: bool,
 status_counts: {verified, unverified, not_found}, state, human_decisions,
 verdict: {decision, score, hard_gates_failed, hard_gates_warned, reasons},
 review_seconds, created_at}
```

### Verdict

```python
{decision: Literal["STRONG_FIT","CONSIDER","WEAK_FIT","BLOCKED","INSUFFICIENT_INFORMATION"],
 score: int | None,           # None when BLOCKED or INSUFFICIENT_INFORMATION
 hard_gates_failed: list[str], hard_gates_warned: list[str],
 reasons: list[{gate, outcome, field, quote_chunk_id, detail}]}
```

## Anchoring rules (implement exactly)

`normalise(text)`:
1. Unicode-normalise NFKC.
2. Replace curly quotes `‘’“”` with straight, en/em dashes `–—` with `-`, non-breaking space with
   space, ellipsis `…` with `...`.
3. Strip markdown emphasis `*_~` and backticks.
4. Collapse all runs of whitespace to a single space.
5. `casefold()`, then strip.

`anchor(field, chunks)`:
- `quote is None or ""` → `not_found`.
- Normalise the quote and the referenced chunk text. If normalised quote is a substring of the
  chunk → `verified`.
- Else if the normalised quote is a substring of the **whole document** → `verified`, but record
  `chunk_mismatch: true` in the run log (model pointed at the wrong chunk).
- Else → `unverified`, and set `value = None` for scoring purposes while keeping the value on
  display for the human.
- `human_supplied` is only settable through the review UI route, never by the model path.

No fuzzy matching. No similarity threshold. No `difflib`. Exact substring after normalisation, and
a paraphrase must fail. That is the requirement.

## Rules engine (implement exactly)

Hard gates, evaluated only on `verified` or `human_supplied` fields:

| gate | fail (→ `BLOCKED`) | warn |
|---|---|---|
| age | `eligibility_age_min` above founder band ceiling | field `unverified`/`not_found` |
| enrolment | page `required` and founder `not_enrolled` | field missing |
| region | founder country explicitly excluded, or sanctioned | field missing |
| team_size | founder `team_size` outside `[min,max]` | field missing |
| deadline | past, or fewer than `lead_time_days` remaining | within `lead_time_days * 2` |
| entry_cost | none | cost > 0 while `wants_prize_money` is false, or travel needed beyond `travel_budget_eur` |

A gate whose input field is unverified yields **warn, never pass**.

Score, only when no gate failed:

```
domain_fit      35   |intersection(profile.domains, domain_focus)| / len(profile.domains) * 35
capability_fit  25   |intersection(profile.stack, stated_needs)| / len(profile.stack) * 25
logistics_fit   20   online_ok(0/10) + deadline_slack(0/5) + team_headroom(0/5)
value_fit       20   prize_present(0/12) + zero_entry_cost(0/8)
bands: >=70 STRONG_FIT, 45-69 CONSIDER, <45 WEAK_FIT
```

Normalise tags through `taxonomy.py`: a lowercase alias map (`ml`→`ai`, `gamedev`→`games`,
`sustainability`→`climate`, `robotics`→`engineering`). Unknown domains contribute 0 and are listed
in `reasons` as `unmatched_tags`, so a zero reads as "not in our vocabulary" and not "not your
field".

If more than 4 of the 12 fields are `not_found`, the decision is `INSUFFICIENT_INFORMATION` and
`score` is `None`. It must not produce a number.

## Prompts to use (verbatim, tune only after M4 passes)

**Extraction system prompt:**
```
You extract eligibility facts from a competition or grant listing.
You are given numbered chunks of page text and a fixed list of fields.
For each field return: value, quote, chunk_id, confidence.
quote must be a VERBATIM contiguous copy of the source sentence, copied character for
character, from the chunk you name. Do not paraphrase, do not shorten, do not fix typos.
If the page does not state a field, return value null, quote null, chunk_id null.
Never invent a quote. Returning null is correct; a fabricated quote is a failure.
Return only JSON matching the schema. No prose.
```

**Narration user prompt:**
```
Below are human-confirmed facts about one opportunity, the founder's profile, and the gate
results. Write: (1) two sentences on why this verdict follows, naming fields;
(2) up to three specific risks, each tied to a field that is unverified, warned or unmatched;
(3) one paragraph arguing against the verdict as strongly as the facts allow.
Do not introduce any fact absent from the table. If you cannot support a claim, say so.
Return JSON: {rationale, risks, counter_argument}.
```

## Milestones

### M0 — Skeleton and schemas
Create the layout, `pyproject.toml` (deps: fastapi, uvicorn, jinja2, pydantic>=2, httpx,
beautifulsoup4, certifi, python-dotenv, pyyaml; dev: pytest, respx), `.gitignore` including `.env`
and `data/`, `.env.example`, `app/schemas.py`, `app/config.py`, `app/taxonomy.py`.

Acceptance:
```bash
pip install -e ".[dev]" && pytest -q
python -c "from app.schemas import FIELD_NAMES; assert len(FIELD_NAMES)==12"
```

### M1 — Anchoring, tests first
Write `tests/test_anchor.py` **before** `app/anchor.py`. Cases required: exact match; whitespace
collapse; curly-quote and en-dash normalisation; markdown `**` stripped; a fabricated sentence
must be `unverified`; a paraphrase of a real sentence must be `unverified`; a real quote with the
wrong `chunk_id` must be `verified` with `chunk_mismatch` set; an empty quote must be `not_found`.

Acceptance: `pytest tests/test_anchor.py -v` → all pass, and the output shows the two negative
cases by name.

### M2 — Chunking
`app/chunk.py`: split markdown on heading and paragraph boundaries into 700–900 token targets,
never mid-sentence, preserving `heading` and sequential `chunk_id`. `tests/test_chunk.py` asserts
chunk ids are contiguous, no chunk loses a sentence boundary, and every input character appears in
exactly one chunk (allowing separator whitespace).

Acceptance: `pytest tests/test_chunk.py -v`, plus a short script that dumps chunk ids and headings
for `tests/fixtures/devpost_like.md` with UTF-8 stdout configured.

### M3 — Fetch with two fallbacks
`app/fetch.py`: `fetch_page(url) -> (markdown, via: str)`. Try Jina Reader with a 30s timeout and a
desktop User-Agent. On failure try `httpx` + BeautifulSoup text extraction. Cache raw result to
`data/raw/{sha1}.md` and return the cached copy if present. `respx` mocks both paths; no live
network in tests.

Acceptance: `pytest tests/ -q` green, and one manual command against a real page:
```bash
python -c "from app.fetch import fetch_page; m,v=fetch_page('https://www.hetic.fr'); print(v, len(m))"
```
must print the via-path and a length, and must not raise.

### M4 — Provider router and extraction
`app/llm.py`: `complete(messages, json_schema, purpose) -> (dict, usage, provider, model)`.
Single provider, reached with the `google-genai` client. Model order comes from `config.py`:
`GEMINI_MODEL` first, then `GEMINI_FALLBACK_MODEL`. On a 429 or a per-model quota error, retry once
on the fallback model and set `failover: true`. On total exhaustion raise `AllProvidersExhausted`;
the caller shows a banner, never a silent fallback. Keep the router generic over a provider list so a
second free provider could be added by editing `.env` alone. One JSON-repair retry
with the parse error appended, then fail loudly.
Gemini runs as `gemini-4-hydrogen`, a reasoning model whose thinking tokens are counted as output.
Pass an explicit thinking budget from config: `GEMINI_EXTRACTION_THINKING_BUDGET` (default 0) for
the extraction call, because a twelve-field verbatim-quote extraction gains nothing from chain of
thought, and the default budget for narration, where reasoning is worth it. Record the budget used
in the run trace so the disclosure's token figures stay honest.

`app/extract.py` builds the extraction prompt from the verbatim text above, calls `complete`,
validates into `[Field]`, and returns `[Chunk]` alongside.

Acceptance: `pytest tests/test_extract.py -v` green using `FakeProvider` (no keys, no network),
including the invalid-JSON repair path and a missing field landing on `not_found`.

### M5 — State machine and rules
`app/state.py`: states `FETCHED → CHUNKED → EXTRACTED → ANCHORED → AWAITING_HUMAN → SCORED →
NARRATED → FINALIZED`. `transition()` rejects skips; `ANCHORED → FINALIZED`,
`ANCHORED → SCORED`, and any move out of `AWAITING_HUMAN` that lacks a decision for each
`unverified` field must raise `IllegalTransition`.

`app/rules.py`: pure functions, no imports from `llm.py`, `fetch.py` or `store.py`.

Acceptance: `pytest tests/test_state.py tests/test_rules.py -v` green. `test_state.py` must include
a test literally named `test_checkpoint_cannot_be_skipped`. `test_rules.py` covers the truth table:
underage, not enrolled, excluded region, team too large, deadline past, deadline in 5 days, paid
entry, an unverified field yielding warn and not pass, and the >4 `not_found` case yielding
`INSUFFICIENT_INFORMATION` with `score is None`.

### M6 — UI, store, docs
- `index.html`: URL box, profile summary, and a paste-text box labelled `manual fallback`.
- `review.html`: the twelve fields in fixed order, each showing value, quote, chunk link, status
  chip. `unverified` rows render first, in red. Per-row controls: confirm / mark wrong / edit value
  / supply quote. `Finalise` disabled until every flagged row has a decision. Below it, the computed
  gates with each reason naming its field, and the narration.
- `shortlist.html`: entries with decision, score, unverified count, provider, model, tokens,
  review seconds.
- `app/store.py`: JSONL appends for `shortlist.jsonl` and `runs.jsonl`.
- `README.md`: it already exists at the repo root with the overview, the documentation index and
  the quickstart. Extend it in place with the working `.env` key steps, how to run tests without
  any key, and the explicit "no paid API plans are used at runtime" line. Do not rewrite it from
  scratch, do not duplicate it, and keep the documentation table intact.
- `Dockerfile` + a one-service `docker-compose.yml` for judge reproduction.
- Re-read `docs/DESIGN_SPEC.md` and `docs/AI_DISCLOSURE.md` against the code you just wrote and
  report any statement that is now inaccurate, instead of leaving it stale.

Acceptance, all of these shown with real output:
```bash
pytest -q
uvicorn app.web:app --port 8000     # then load a listing and complete one run in the browser
grep -rn "sk-\|api_key\|AIza" --include=*.py --include=*.html --include=*.json . | grep -v ".env.example"
git log --oneline -1 && git status --short   # .env and data/ must not appear
```
The grep must return nothing but empty placeholders. The final run must have produced a
`data/shortlist.jsonl` line whose `human_decisions` object is non-empty.

## Reporting format after each milestone

```
M<n> — <name>
commands run: <exact>
output: <pasted, trimmed to the relevant lines>
files created: <list>
deviations from brief: <list, or "none">
blocking questions: <list, or "none">
```

Stop and ask if: a frozen decision is impossible to implement as written, a provider rejects the
configuration, or an acceptance check cannot pass after two honest attempts. Do not weaken a test
to make it pass. Do not remove the anchoring exactness requirement to make more fields verify.
