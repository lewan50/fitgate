# Gemini build prompts (M0-M6)

Paste-ready prompts for building FitGate conversationally in **Google AI Studio** instead of
handing the repo to a coding agent. They mirror `prompts/APPLET_BUILDER_PROMPT.md`; that file is the
authoritative spec, this one is its chat-shaped twin. **If the two ever disagree, the brief wins and
this file must be corrected.**

Written for the current runtime design: Google AI Studio only, `gemini-4-hydrogen` with
`gemini-3.5-flash-lite` as a per-model fallback, no OpenRouter, no Groq.

## How to use this file

1. Open one AI Studio chat. Set **temperature 0.2**.
2. Paste **PASTE FIRST** and wait for the model to answer.
3. Paste M0, then M1, then M2, and so on. Save each file it returns to the exact path it names.
4. After every milestone, run its acceptance command **locally** and paste the real output back into
   the chat. Do not accept a milestone on the model's assurance that it works.
5. If a reply stops mid-file, say `continue the current file only, from the line it stopped at`.
   Never ask for the file again from scratch; you get a different implementation.
6. If you start a fresh conversation, re-paste **PASTE FIRST** in full.

Two things to watch for, both of which have bitten on this design before:

- **`difflib`, `SequenceMatcher`, or any similarity threshold in `anchor.py`.** A model will reach for
  one because it makes more fields verify. That quietly deletes the project's entire guarantee. Read
  `anchor.py` yourself after M1; a paraphrase must fail, by design.
- **The M5 constraint evaporates by M6.** Re-paste rule 3 and the M5 gate list into the M6 message,
  or the review UI will render the verdict before the checkpoint.

---

## PASTE FIRST

```text
CONTEXT - keep these rules in force for every milestone in this conversation.

Project: FitGate, a local-first Python web app for a student AI challenge. It screens one
grant or hackathon listing at a time: extracts twelve structured fields from a page, proves
each value came from a real sentence in that page, requires a human to confirm the evidence
BEFORE any verdict is computed, then scores with deterministic rules, then has a model write
the rationale from the confirmed facts only. It never acts outside the machine.

OUTPUT FORMAT: for every file, one line "### FILE: relative/path" followed by one fenced code
block with the complete file. No truncation, no "rest here", no TODO, no stub returning canned
success. Never summarise the code back to me.

HARD RULES
1. Python 3.11, pydantic v2, type-annotated. Deps: fastapi, uvicorn, jinja2, pydantic>=2, httpx,
   beautifulsoup4, certifi, python-dotenv, pyyaml, google-genai; dev: pytest, respx.
2. No agent framework, no database server, no vector store, no queue, no auth, no multi-user.
3. No fuzzy matching anywhere. No difflib, no SequenceMatcher, no similarity threshold.
   Citation checking is exact substring after normalisation, and a paraphrase must FAIL.
   This is the graded requirement of the project. Never weaken it to make a test pass.
4. No code comments unless the WHY is non-obvious. One short line max. No docstring essays.
5. Windows console on the dev machine is cp1252: any script that prints extracted page text
   must call sys.stdout.reconfigure(encoding="utf-8", errors="replace") first.
6. Never log, print, or store an API key. Keys come from env only.
7. Tests must pass with no network and no keys.
8. Write the test file before the implementation file whenever a milestone names tests.

RUNTIME PROVIDER: Google AI Studio free tier only, reached with the google-genai client.
GEMINI_MODEL=gemini-4-hydrogen is primary and GEMINI_FALLBACK_MODEL=gemini-3.5-flash-lite is
retried once on a 429 or a per-model quota error, because Google issues rate limits per model.
No OpenRouter, no Groq, no Hugging Face, no paid plan, no billing account linked.

FROZEN SCHEMA - use these names verbatim
FIELD_NAMES (exactly twelve, this order): title, organizer, deadline_utc, prize,
  eligibility_age_min, eligibility_enrollment, eligibility_team_size, eligibility_region,
  participation_mode, domain_focus, application_url, entry_cost
Field: name str, value Any|None, quote str|None, chunk_id int|None, confidence float,
  status Literal["verified","unverified","not_found","human_supplied"], chunk_mismatch bool=False
Chunk: chunk_id int, heading str|None, text str
ExtraRule: value str, quote str, chunk_id int
Verdict: decision Literal["STRONG_FIT","CONSIDER","WEAK_FIT","BLOCKED","INSUFFICIENT_INFORMATION"],
  score int|None, hard_gates_failed list[str], hard_gates_warned list[str], reasons list[dict]

ENVIRONMENT VARIABLES the config must read, and nothing else:
GEMINI_API_KEY, GEMINI_MODEL, GEMINI_FALLBACK_MODEL, GEMINI_EXTRACTION_THINKING_BUDGET,
GEMINI_NARRATION_THINKING_BUDGET, LLM_ORDER, LLM_TIMEOUT_SECONDS, LLM_JSON_REPAIR_RETRIES,
JINA_READER_BASE, FETCH_TIMEOUT_SECONDS, CHUNK_TARGET_TOKENS, PROFILE_PATH, DATA_DIR

Reply "ready" and wait for the first milestone.
```

---

## M0 - skeleton and schemas

```text
MILESTONE M0. Create the project skeleton. No fetching, no models, no rules, no UI.

FILE pyproject.toml
  project name fitgate, requires-python >=3.11, the dependency list from the rules above, and a
  dev optional group with pytest and respx. Configure setuptools so `pip install -e .` finds the
  app package.

FILE .gitignore  -  must ignore .env and data/
FILE app/__init__.py (empty)
FILE app/schemas.py  -  Field, Chunk, ExtraRule, Verdict, and FIELD_NAMES exactly as specified.
FILE app/config.py   -  one frozen dataclass or pydantic Settings object loaded from the named
  environment variables, with defaults matching .env.example. Mask every key in __repr__ and in
  any exception message so a printed config object cannot leak a key.
FILE app/taxonomy.py
  TAG_ALIASES: dict mapping lowercase variants onto canonical tags, including at least ml to ai,
    gamedev to games, sustainability to climate, robotics to engineering.
  normalise_tag(tag: str) -> str   lowercase, strip, collapse internal whitespace, resolve alias
  overlap(a: list[str], b: list[str]) -> tuple[list[str], list[str]]
    returns (matched_canonical_tags, unmatched_tags_from_b). Deterministic set logic, no model call.

ACCEPTANCE I will run locally:
  pip install -e ".[dev]"
  pytest -q
  python -c "from app.schemas import FIELD_NAMES; assert len(FIELD_NAMES)==12"
  python -c "from app.config import load_config; c=load_config(); print(repr(c))"
The last one must print the config with the key masked, not empty and not revealed.
```

---

## M1 - quote anchoring

```text
MILESTONE M1. Build the citation checker. Nothing else. No LLM calls, no fetching, no rules.

FILE app/anchor.py
normalise(text) applies in this exact order:
  1 unicodedata NFKC
  2 curly quotes and to straight, typewriter apostrophe and double quote
  3 en and em dash to hyphen
  4 non-breaking space to space
  5 ellipsis character to three periods
  6 strip the markdown emphasis characters asterisk, underscore, tilde, and backtick
  7 collapse every run of whitespace to a single space
  8 casefold then strip

anchor(field: Field, chunks: list[Chunk], document: str) -> Field, returns a NEW Field and never
mutates the input:
  - quote None or empty after normalisation   -> status "not_found", value None
  - normalised quote is a substring of the normalised text of the chunk whose chunk_id matches
                                             -> status "verified"
  - else it is a substring of the whole normalised document
                                             -> status "verified", chunk_mismatch True
  - else                                     -> status "unverified" AND value None
  - status "human_supplied" is never produced by this function, only by the UI route

FILE tests/test_anchor.py, written BEFORE anchor.py. These exact test names, all passing:
  test_exact_quote_verifies
  test_whitespace_runs_collapse_and_still_verify
  test_curly_quotes_and_en_dash_normalise_and_verify
  test_markdown_bold_markers_are_stripped_and_verify
  test_fabricated_quote_is_unverified
  test_paraphrased_quote_is_unverified
  test_wrong_chunk_id_falls_back_to_document_and_flags_mismatch
  test_empty_quote_is_not_found
  test_unverified_field_value_is_withheld
  test_input_field_is_not_mutated
Build chunks and fields with plain literals in the tests. No fixtures needed yet.

If exact substring matching makes either negative test pass, the normalisation list is wrong:
fix normalisation, never the test.

When done, print the command that runs these tests and state what a green result proves.
```

---

## M2 - chunking

```text
MILESTONE M2. Build the chunker. No LLM calls, no fetching, no rules.

FILE app/chunk.py
  split_markdown(text: str, target_tokens: int = 800) -> list[Chunk]
  - split on heading lines and blank-line paragraph boundaries, never inside a sentence
  - accumulate paragraphs until roughly target_tokens, estimating tokens as
    round(len(words) * 1.35), with no external tokenizer dependency
  - chunk_id sequential starting at 1, no gaps
  - heading holds the most recent markdown heading text seen above the chunk, None before the
    first heading
  - a paragraph longer than the target becomes its own chunk rather than being cut mid-sentence

FILE tests/test_chunk.py
  test_chunk_ids_are_contiguous_starting_at_one
  test_no_chunk_splits_a_sentence
  test_every_non_whitespace_input_character_appears_in_exactly_one_chunk
  test_heading_is_carried_from_the_preceding_markdown_heading
  test_oversized_single_paragraph_is_not_split_mid_sentence
  test_empty_input_returns_no_chunks

Also give me a short script I can run by hand that dumps chunk ids, headings and token estimates
for any markdown file, with UTF-8 stdout configured for Windows.

Then give the pytest command and one sentence on what green means.
```

---

## M3 - fetching with fallbacks

```text
MILESTONE M3. Build page fetching. Still no model calls, no rules, no UI.

FILE app/fetch.py
  fetch_page(url: str, data_dir: str = "data") -> tuple[str, str] returning (markdown, via),
  where via is one of "jina", "direct", "cache".
  - Jina Reader first: GET {JINA_READER_BASE}/{url} with a desktop browser User-Agent and an
    X-Return-Format: markdown header, timeout FETCH_TIMEOUT_SECONDS
  - on any network or HTTP failure, fall back to a direct httpx GET with the same User-Agent and
    certifi's TLS store, then convert HTML to readable text with BeautifulSoup: drop script, style,
    nav, footer and svg; render headings as markdown hashes; keep paragraphs; collapse whitespace.
    Do not fabricate markdown that was not in the DOM.
  - cache each successful result at data/raw/{sha1-of-url}.md and return it with via "cache" when
    the file already exists, so a listing can be re-screened offline
  - raise FetchError with a clear message when both paths fail, so the caller can show the paste
    box. Never return an empty string as if it succeeded.
  - redact any token-looking query parameter before logging a URL

FILE tests/test_fetch.py using respx only, no real network
  test_jina_success_returns_markdown_and_via_jina
  test_jina_failure_falls_back_to_direct_and_via_direct
  test_direct_html_conversion_drops_script_and_style_nodes
  test_second_call_uses_cache_and_makes_no_http_request
  test_both_paths_failing_raises_fetch_error_not_empty_string
  test_no_api_key_appears_in_logs

ACCEPTANCE: the pytest command, plus a manual one-liner that fetches one real public page and
prints via and character count without raising. Direct HTTPS from curl on the dev machine can fail
with a schannel untrusted-root error, which is exactly why Jina first and httpx with certifi are both
required.
```

---

## M4 - provider router and extraction

```text
MILESTONE M4. Wire the model and the extraction call. One provider, two models.

FILE app/llm.py
  complete(messages: list[dict], json_schema: dict, purpose: str)
    -> tuple[dict, Usage, str, str]   # parsed json, usage, provider_used, model_id
  - single provider, reached with the google-genai client; keep the code generic over a provider
    list so a second free provider could be added by editing .env alone
  - model order from config: GEMINI_MODEL (gemini-4-hydrogen) first, then GEMINI_FALLBACK_MODEL
    (gemini-3.5-flash-lite)
  - on a 429 or a per-model quota error, retry once on the fallback model and set failover True.
    Rate limits are issued per model, so this survives the primary's daily request cap; a
    project-level stop exhausts both.
  - gemini-4-hydrogen is a reasoning model and its thinking tokens are counted as output. Pass an
    explicit thinking budget from config: GEMINI_EXTRACTION_THINKING_BUDGET (default 0) for the
    purpose="extraction" call, because a twelve-field verbatim-quote extraction gains nothing from
    chain of thought, and GEMINI_NARRATION_THINKING_BUDGET (default) for purpose="narration".
    Return the budget actually used so it lands in the run trace.
  - record input_tokens, output_tokens, latency_ms, model_id, provider, failover, thinking_budget
  - if both models fail, raise AllProvidersExhausted. Never hardcode a model, never fabricate a
    result, never silently switch to a paid plan.
  - mask keys in every exception message
  - include a FakeProvider that returns fixture JSON so tests never touch the network

FILE app/extract.py
  extract_fields(chunks: list[Chunk], profile: dict) -> tuple[list[Field], list[ExtraRule]]
  Embed the extraction system prompt verbatim, character for character:

You extract eligibility facts from a competition or grant listing.
You are given numbered chunks of page text and a fixed list of fields.
For each field return: value, quote, chunk_id, confidence.
quote must be a VERBATIM contiguous copy of the source sentence, copied character for
character, from the chunk you name. Do not paraphrase, do not shorten, do not fix typos.
If the page does not state a field, return value null, quote null, chunk_id null.
Never invent a quote. Returning null is correct; a fabricated quote is a failure.
Return only JSON matching the schema. No prose.

  - pass chunks numbered so the model can name a chunk_id
  - one JSON-repair retry maximum, appending the parse error text to the conversation, then fail loudly
  - a field absent from the model output becomes status "not_found", never a default value
  - run anchor() over every field immediately and return the anchored list

FILE tests/test_extract.py using FakeProvider only, no keys and no network
  test_valid_payload_produces_twelve_fields_in_declared_order
  test_fabricated_quote_from_fixture_becomes_unverified
  test_missing_field_becomes_not_found_not_defaulted
  test_invalid_json_triggers_one_repair_retry_then_succeeds
  test_invalid_json_twice_raises
  test_quota_error_retries_fallback_model_and_sets_failover
  test_both_models_failing_raises_all_providers_exhausted
  test_extraction_uses_zero_thinking_budget_and_narration_uses_default
  test_key_never_appears_in_raised_message

Print the pytest command and note explicitly that green here needs no API key at all.
```

---

## M5 - state machine and rules

```text
MILESTONE M5. Build the checkpoint enforcement and the deterministic scorer. This milestone contains
no model call anywhere. rules.py and state.py must import nothing from llm.py or fetch.py.

FILE app/state.py
  states: FETCHED, CHUNKED, EXTRACTED, ANCHORED, AWAITING_HUMAN, SCORED, NARRATED, FINALIZED
  legal transitions in order only, with ANCHORED to AWAITING_HUMAN as the mandatory gate.
  transition(current, target, context) raises IllegalTransition for any skip. Explicitly impossible:
  ANCHORED to SCORED, ANCHORED to FINALIZED, and leaving AWAITING_HUMAN for any state while a field
  has status "unverified" or "not_found" without a recorded human decision. Decisions are confirm,
  mark_wrong, edit_value, supply_quote.

FILE app/rules.py - pure functions, deterministic, no model call
  evaluate(fields: list[Field], profile: dict) -> Verdict
  Hard gates, evaluated only on fields with status verified or human_supplied:
    age          fail when eligibility_age_min exceeds the founder age band ceiling;
                 warn when that field is unverified or not_found
    enrolment    fail when the page requires enrolment and the founder is not_enrolled; warn missing
    region       fail when the founder country is explicitly excluded or sanctioned; warn missing
    team_size    fail when the founder team size is outside the page min or max; warn missing
    deadline     fail when already past; warn when fewer than lead_time_days remain
    entry_cost   never fails; warn when cost is above zero while wants_prize_money is false, or when
                 travel is needed beyond travel_budget_eur
  A gate whose input field is unverified yields WARN and may never yield PASS.
  Score, computed only when no gate failed:
    domain_fit     35 * |profile domains intersect domain_focus| / len(profile domains)
    capability_fit 25 * |profile stack intersect stated needs| / len(profile stack)
    logistics_fit  20 = online_ok 10 + deadline_slack 5 + team_headroom 5
    value_fit      20 = prize_present 12 + zero_entry_cost 8
    bands: >=70 STRONG_FIT, 45 to 69 CONSIDER, below 45 WEAK_FIT
    tags normalised through taxonomy.normalise_tag; unmatched tags are listed in reasons as
    unmatched_tags so a zero reads as "not in our vocabulary" and not "not your field"
  If more than four of the twelve fields are not_found, decision is INSUFFICIENT_INFORMATION and
  score is None. It must not emit a number.
  Every entry in reasons names its gate, outcome, field and quote_chunk_id.

FILE tests/test_state.py
  test_checkpoint_cannot_be_skipped
  test_anchored_to_scored_raises
  test_leaving_awaiting_human_with_undecided_unverified_field_raises
  test_full_legal_path_to_finalized
FILE tests/test_rules.py covering each gate both ways: underage, not enrolled, excluded region, team
  too large, deadline past, deadline in five days, paid entry, unverified_yields_warn_not_pass,
  more_than_four_not_found_yields_insufficient_and_score_none, blocked_decision_has_no_score
FILE tests/test_llm_absent_from_rules.py asserting rules.py and state.py import no llm or fetch
  module by parsing the source files' import statements.

Print both pytest commands and the single grep that proves rules.py contains no model call.
```

---

## M6 - UI, store, narration, docs

```text
MILESTONE M6. Finish the product. Deliver file by file so nothing gets compressed: app/narrate.py,
then app/store.py, then app/web.py, then each template, then the README edit. Ask me before each
group if you need room. If you run short, stop and tell me which file is next instead of truncating.

FILE app/narrate.py
  narrate(fields, profile, verdict) -> dict with rationale, risks, counter_argument.
  It must NOT receive page text or chunks, only the confirmed facts table, the profile and the gate
  results, called with purpose="narration" so it uses the default thinking budget. Embed this user
  prompt verbatim:

Below are human-confirmed facts about one opportunity, the founder's profile, and the gate
results. Write: (1) two sentences on why this verdict follows, naming fields;
(2) up to three specific risks, each tied to a field that is unverified, warned or unmatched;
(3) one paragraph arguing against the verdict as strongly as the facts allow.
Do not introduce any fact absent from the table. If you cannot support a claim, say so.
Return JSON: {rationale, risks, counter_argument}.

FILE app/store.py
  append_shortlist(record) and append_run(record) writing data/shortlist.jsonl and data/runs.jsonl,
  one JSON object per line, created_at ISO UTC, UTF-8. A run record carries run_id, url, fetched_via,
  raw_sha1, n_chunks, provider_used, model_id, thinking_budget, input_tokens, output_tokens,
  latency_ms, failover, status_counts, state, human_decisions, verdict, review_seconds, created_at.

FILE app/web.py plus templates/index.html, review.html, shortlist.html
  index: URL box, profile summary, and a paste-text box labelled manual fallback.
  review: the twelve fields in the fixed declared order, including empty ones, each row showing value,
    the verbatim quote, the chunk link and the status chip. Rows with status unverified or not_found
    render FIRST, in red, above everything else. Per-row controls: confirm, mark wrong, edit value,
    supply quote. Finalise stays disabled until every flagged row has a decision. The verdict block
    renders only after Finalise. Below it show the gate list with each reason naming its field, the
    score arithmetic, and the narration.
  shortlist: one row per record with decision, score, unverified count, model, thinking budget,
    tokens, review seconds.
  Light and dark theme, both legible on a phone, since that is how the team reviews it.

FILE tests/test_store.py and tests/test_web.py
  test_shortlist_record_contains_human_decisions_model_and_chunk_ids
  test_review_rejects_finalise_with_undecided_unverified_field
  test_verdict_is_not_computed_before_finalise
  test_no_api_key_reaches_the_browser_html

Then extend the existing README.md in place. Do not rewrite it and keep its documentation table
intact: add the working key setup steps for a single AI Studio key, how to run the tests with no key
at all, and one explicit line that no paid API plan is used at runtime. Add a Dockerfile and a
single-service docker-compose.yml.

Finally re-read docs/DESIGN_SPEC.md and docs/AI_DISCLOSURE.md against the code you wrote, and list
every statement in those files your implementation made inaccurate, instead of leaving them stale.
```

---

## Local verification before you call the build done

```bash
pytest -q
grep -rniE "difflib|sequencematcher|similarity|get_close_matches" app/ tests/
grep -rniE "sk-[a-z0-9]{10,}|AIza[0-9A-Za-z_-]{20,}|ghp_[A-Za-z0-9]{20,}" . --include=*.py --include=*.html --include=*.md
uvicorn app.web:app --port 8000
```

The second command must return **nothing**. If it finds `difflib` or a similarity threshold in
`anchor.py`, the citation guarantee is gone and every downstream claim about verifiable sources is
false; fix it before writing a single line of the demo script against this build.
