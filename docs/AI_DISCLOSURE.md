# AI Disclosure Statement

Challenge requirement: every model, provider and tool used, its role in the agent, the plan
used (free tier or open-weight), and an estimate of tokens or calls per run.

Estimates below are derived from the prompt sizes in the design spec, and are marked `estimate`.
`data/runs.jsonl` records the actual figures per run; section 5 shows both side by side so the
estimate and the measurement are never confused.

---

## 1. Runtime models (the agent's own inference)

One provider, on the free tier. No paid credits, no paid API plan, no premium subscription is used
at runtime, in development, or for the demo.

| # | Provider | Plan | Model(s) | Role in the agent | Calls per run |
|---|---|---|---|---|---|
| 1 | Google AI Studio (Gemini API) | Free tier, Standard inference, no billing account linked | `gemini-4-hydrogen` primary, `gemini-3.5-flash-lite` fallback | Both model calls: structured field extraction from the opportunity page with a verbatim quote per field, then rationale generation from the human-confirmed facts table only | 2 (extraction + narration) |

OpenRouter, Groq and Hugging Face are **not used**. OpenRouter and Groq were part of an earlier
three-provider design and were dropped in favour of a single free provider: one key, one quota to
track, and one thing for a judge to reproduce. Hugging Face Inference was never adopted because its
unauthenticated free endpoint is rate-limited and does not guarantee a specific model.

Model identifiers are read from `.env`, never hardcoded, because free-tier availability rotates. The
models above were confirmed on **2026-11-30**: the free-tier model list was read from the official
pricing page, and `gemini-4-hydrogen` is the model available in the team's AI Studio project. Re-run
these two checks the week of the demo and update this table rather than trusting any name in it:

```bash
# Models your key can actually call
curl -s "https://generativelanguage.googleapis.com/v1beta/models?key=$GEMINI_API_KEY"

# Your live per-model rate limits, which are per model and per project
# https://aistudio.google.com/rate-limit
```

If a model is unavailable on demo day, the fix is a one-line change in `.env`. The verdict logic does
not depend on which model runs, because the citation check happens in code after the model returns.

**What the single provider costs us, stated plainly.** The three-provider router existed to survive
free-tier 429s. Collapsing to one provider removes cross-provider failover, so exhaustion now stops
the run. Two mitigations remain: rate limits are issued **per model**, so the fallback model keeps
working after the primary's daily request cap is spent; and when both are spent the app halts with an
explicit banner and offers manual fact entry, so the review workflow can still be demonstrated. A
project-level stop kills both models at once, which is the residual risk this choice accepts.

Nothing else performs inference. The verdict, the score, the gates, and the citation check
are deterministic Python and involve no model at all.

## 2. Non-LLM external services

| Service | Plan | Role | Calls per run |
|---|---|---|---|
| Jina Reader (`r.jina.ai`) | Free, keyless path | Renders the opportunity page to markdown so client-side pages can be read | 1 |
| Direct `httpx` fetch | n/a | Fallback when Jina fails. Reaches only the founder-supplied URL | 0 or 1 |

No tracking, no analytics, no third-party data broker.

## 3. Frameworks, libraries and open-source components (declared per rule 4)

- Python 3.11+, FastAPI, Jinja2 — web app and review UI
- `pydantic` — schema enforcement on model output
- `httpx`, `beautifulsoup4`, `certifi` — fallback fetching
- `python-dotenv` — local key loading from `.env`
- `pytest` — offline tests with a fake provider
- `google-genai` — the Gemini client, and the only inference SDK in the project
- Mermaid (diagram rendering in docs) and Excalidraw (submission diagram)

No pre-existing project template, starter kit, or boilerplate repository was used as the
codebase. Everything in `app/` was written for this challenge.

## 4. AI-assisted building (declared as required)

AI tools helped build the project. They are **not** part of the agent's runtime.

| Tool | Role in building | Plan and how it was paid for |
|---|---|---|
| Qoder (agentic coding assistant) | Architecture options and selection, this design specification, all submission documents in `docs/`, the build brief and milestone prompts in `prompts/`, repository setup | Included team quota plus **reward-claimed add-on credits, nothing purchased**. Not an agent runtime dependency; no Qoder model is ever called by the app |
| Google AI Studio chat, `gemini-4-hydrogen` | Writes `app/`, `templates/` and `tests/` by executing the M1-M6 prompts in conversation | Free tier of the same AI Studio account, chat product only. AI Studio usage is free of charge unless a paid API key is linked to the project |
| No image, video or code-generation service beyond the two above | — | — |

If any other assistant touches this project before submission, add a row here. An incomplete
disclosure is the disqualifying risk, not a long one.

None of these run inside FitGate. Removing all of them changes nothing about what the agent does
at runtime: the same provider, the same prompts, the same deterministic checks. The
architecture, the anchoring rule and the gate design were decided by the team, and the assistants
wrote and reviewed them.

## 5. Estimated tokens and calls per run

Per single opportunity screened, happy path (two model calls):

| Stage | Input tokens | Output tokens |
|---|---|---|
| Extraction (call 1) | ~7,600 (page chunks ~6,000, profile criteria ~400, instructions and schema ~1,200) | ~1,100 |
| Narration (call 2) | ~1,300 (confirmed facts and gate results only) | ~500 |
| **Total** | **~8,900** | **~1,600** |

**~10,500 tokens per opportunity.**

Worst case, with one JSON repair retry and one model fallback: ~20,000 tokens across
4 model calls.

Non-model calls per run: 1 Jina Reader request, 0 or 1 direct fetch.

**A correction the model choice forces on these figures.** `gemini-4-hydrogen` is a reasoning
model, and per the provider's own pricing note every token it processes is counted, **including
thinking tokens, which are charged as output**. The ~1,600 output estimate above describes
non-reasoning prose generation, so if the narration call runs with the model's default thinking
budget the measured output will land materially higher than the estimate. Two responses are built
in: the extraction call requests a bounded thinking budget (`GEMINI_EXTRACTION_THINKING_BUDGET=0`),
because a structured twelve-field extraction gains nothing from chain-of-thought and the quote has
to be verbatim regardless, while the narration call keeps the default budget where reasoning is
actually worth paying for. Whichever is used is recorded in `data/runs.jsonl`, so the measured column
below is the published figure and the estimate is only the prior.

### Estimate and measured values side by side

| Quantity | Design estimate | Measured (appended from `data/runs.jsonl`) |
|---|---|---|
| Model calls per opportunity, happy path | 2 | |
| Model calls, worst case (repair retry + failover) | 4 | |
| Input tokens per run | ~8,900 | |
| Output tokens per run | ~1,600 | |
| Total tokens per run | **~10,500** | |
| Non-model HTTP requests per run | 1 Jina Reader, 0-1 direct fetch | |
| Wall-clock per run, including model latency | ~40-90 s, higher than a non-reasoning model would be | |
| Model fallback used during demo recording | 0 expected; any fallback run is labelled, not hidden | |

Generate the measured column after the demo runs are recorded, and paste the output verbatim:

```bash
python - <<'PY'
import json, pathlib
rows = [json.loads(l) for l in pathlib.Path("data/runs.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
for r in rows:
    print(f"{r['run_id'][:8]}  {r['provider_used']:<12} {r['model_id']:<38} "
          f"in={r['input_tokens']:<6} out={r['output_tokens']:<6} "
          f"{r['latency_ms']/1000:.1f}s  failover={'yes' if r['failover'] else 'no'}")
if rows:
    mean_in = sum(r['input_tokens'] for r in rows) / len(rows)
    mean_out = sum(r['output_tokens'] for r in rows) / len(rows)
    print(f"\n{len(rows)} runs, mean total tokens: {mean_in + mean_out:.0f}")
PY
```

The estimate stands as the published figure if a measured row is missing. Nothing in this document
claims a measurement that was not logged.

## 6. Frugality and quota headroom

| Provider and model | Binding free-tier limit | Runs per day implied |
|---|---|---|
| Gemini free tier, `gemini-4-hydrogen` | Requests/day and tokens/day issued **per model**; read yours at aistudio.google.com/rate-limit | the binding number for a screening session |
| Gemini free tier, `gemini-3.5-flash-lite` | Separate per-model requests/day, so it absorbs traffic after Hydrogen's cap is spent | extends a session, does not extend a project-level stop |

Two calls per opportunity means the daily request cap divides directly into run count. Check the
rate-limit page **before scheduling a measurement session**, because it decides whether the
Time-Saved Report can carry measured numbers or only estimates.

Free-tier limits are published by each provider and move without notice, so this table records the
binding constraint type rather than a number that will drift. The design consequences below do not
depend on the exact figures:

- Two calls per run is deliberate. A third "devil's advocate" call was cut because it added
  cost and latency without adding a checkable guarantee.
- The router tries providers in order and stops. There is no loop that would re-call a model
  repeatedly on a hard page.
- Judge-facing cost is zero: they clone the repo, add their own free AI Studio key, run it locally.

### Proving the free-tier claim

The Gemini API tier is decided by the **Cloud billing account linked to the project**, not by any
consumer subscription. AI Studio publishes four usage tiers — Free, Tier 1, Tier 2, Tier 3 — and
Free is what an active project with **no billing account** gets. A consumer Google AI plan does not
appear in that system and does not change an API key's tier; conversely, linking billing to one
billing account moves **every** project under it to a paid tier. Two consequences for verification:

- A project cannot quietly be paid while claiming free. Check the **Plan** column at
  `aistudio.google.com/api-keys`; anything marked "Paid" is out of policy for this runtime.
- Prepay balances fail closed. When a prepay credit balance reaches $0 the keys stop with HTTP 402
  rather than silently downgrading, so a paid-funded run cannot masquerade as a free one.

Evidence to capture and attach for the judges:

| Evidence | What it shows |
|---|---|
| AI Studio API-keys page | The project's Plan reads **Free**, no paid key in use |
| AI Studio Projects page | The action offered is "Set up billing", i.e. **no billing account is linked** |
| AI Studio Billing page | No Prepay balance, no auto-reload configured, nothing to be charged |
| AI Studio rate-limit page | The per-model free-tier limits actually in force on demo day |

Model availability is also tier-dependent and was checked on 2026-11-30: `gemini-2.5-flash`,
`gemini-2.5-pro`, `gemini-3.1-flash-lite`, `gemini-3.5-flash-lite`, `gemini-3.6-flash`,
`gemini-3.8-flash` and `gemini-4-hydrogen` list **Free of charge** input and output pricing, while
`gemini-4-carbon`, `gemini-4-argon`, `gemini-4-neon`, `gemini-omni-1.2-flash` and `genie-4` are
explicitly unavailable on the free tier. Picking one of the latter would make the run non-compliant
even if the account is otherwise unbilled.

One trade-off has to be stated rather than buried: the free tier's terms say submitted content **is
used to improve Google products**. Paying would switch that off, and paying is not permitted here.
That is the direct reason the inputs are a public listing URL and a synthetic profile with no names,
contact details or personal documents — see `RESPONSIBLE_AI.md`.

## 7. Secrets handling

- `.env` holds the single AI Studio key. `.env` is in `.gitignore`; `.env.example` ships with
  empty values and comments only.
- No key, token or credential appears in the repository, the demo video, the architecture
  diagram, the shortlist files, or the run traces.
- Provider keys are sent only to that provider's own API endpoint, from the local backend.
  The browser never receives a key, and no key is placed in client-side JavaScript.
- Before publishing, run a secret scan over the whole history and the recorded video frames.
- The configuration surface is thirteen variables and **one of them is a credential**. The other
  twelve — model ids, thinking budgets, timeouts, retry counts, the Jina base URL, chunk target,
  profile path, data directory — are ordinary settings that are safe to publish as defaults, and the
  full classification is a table in `README.md`. AI Studio's Build-mode form labels all of them
  "Secret value" because that is how it injects environment variables; that label is a UI default,
  not a statement about sensitivity.
- When the app is run inside AI Studio Build mode rather than locally, the key is held in Google's
  credential store instead of in a repo file. That is the intended place for it and is not a
  published secret, but it does mean the hosted instance consumes **our** free-tier allowance on
  every visitor's run, which is why the repository and a judge's own free key are the primary test
  route rather than the deployed app.

## 8. Data governance summary

Input is a public listing URL and a locally stored profile with no personal documents.
Output is a local JSONL record. Nothing is uploaded anywhere except the fetch request to the
page being screened and the inference request to the selected provider. Synthetic data is
used in the repository, tests, and fixtures. See `RESPONSIBLE_AI.md`.
