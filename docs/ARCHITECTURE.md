# Architecture diagram

The Devpost submission needs one architecture diagram. This file is the source: a Mermaid
version that renders in GitHub and in the repo README, plus the layout notes for the Excalidraw
version you submit as an image.

Render Mermaid locally with `npx -y @mermaid-js/mermaid-cli -i docs/ARCHITECTURE.md -o docs/architecture.html`
or paste the blocks into https://mermaid.live and export SVG/PNG.

---

## 1. Pipeline, with the human gate and the enforcement point

```mermaid
flowchart TD
    A[Opportunity URL] --> B["fetch.py<br/>Jina Reader<br/>fallback httpx<br/>fallback manual paste"]
    B --> C["chunk.py<br/>numbered text chunks"]
    C --> D["extract.py<br/>LLM call 1<br/>Gemini AI Studio free tier<br/>12 fields, quote + chunk_id each"]
    D --> E["anchor.py<br/>exact-substring check<br/>verified / unverified / not_found"]
    E --> F{"AWAITING_HUMAN<br/>review UI<br/>confirm, mark wrong, edit, supply"}
    F -->|every flagged field decided| G["rules.py<br/>6 hard gates<br/>4 weighted dimensions<br/>deterministic, no LLM"]
    G --> H["narrate.py<br/>LLM call 2<br/>confirmed facts only"]
    H --> I["store.py<br/>shortlist.jsonl<br/>runs.jsonl audit trace"]

    E -.->|quote not found in source| X[value withheld from scoring]
    X -.-> F
    F -.->|"ANCHORED to FINALIZED<br/>is an illegal transition"| Y[test_state.py proves the gate<br/>cannot be skipped]

    classDef human fill:#f7d774,stroke:#8a6d00,stroke-width:2px,color:#000
    classDef deterministic fill:#c8e6c9,stroke:#2b6b32,color:#000
    classDef llm fill:#bbdefb,stroke:#1a5b8a,color:#000
    class F human
    class E,G deterministic
    class D,H llm
```

Read left to right, the diagram says: two model calls, three deterministic checks, one human
decision, one external action that never happens.

## 2. Where trust is established, in order

```mermaid
sequenceDiagram
    participant U as Founder
    participant W as Review UI
    participant A as anchor.py
    participant L as LLM provider
    participant R as rules.py
    participant S as shortlist.jsonl

    U->>W: paste listing URL
    W->>L: chunks + profile criteria + schema
    L-->>W: 12 fields, each with quote and chunk_id
    W->>A: verify every quote against its chunk
    A-->>W: verified / unverified / not_found
    Note over W: unverified values are withheld,<br/>never defaulted
    W->>U: evidence table, quotes visible, decisions required
    U->>W: confirm, correct, or supply each field
    W->>R: confirmed fields only
    R-->>W: gates, score band, reasons naming fields
    W->>L: facts table only, no page text
    L-->>W: rationale, risks, counter-argument
    W->>S: append record with decisions, provider, model, tokens, seconds
```

The two points worth narrating in the video: the `A-->>W` line, and the last `W->>R` line that
says *confirmed fields only*.

## 3. Provider routing and model fallback

One free provider. The resilience that remains is **per-model**, because Google issues rate limits
per model rather than per account, so the fallback keeps working after the primary's daily cap is
spent. A project-level stop exhausts both, which is the risk this simplification accepts in exchange
for one key and one quota to reproduce.

```mermaid
flowchart LR
    C[config.py<br/>provider list + model ids from .env] --> H{gemini-4-hydrogen<br/>AI Studio free tier}
    H -->|ok| OK[extraction or narration result]
    H -->|429 or per-model quota| F{gemini-3.5-flash-lite<br/>same provider}
    F -->|ok| OK
    F -->|both spent| STOP[stop with explicit banner<br/>manual fact entry offered<br/>no silent paid fallback]
    OK --> T[(runs.jsonl<br/>provider, model, thinking budget,<br/>latency, tokens, failover flag)]
```

The provider list stays in config rather than in code, so a second free provider could be reinstated
by editing `.env` alone.

## 4. Runtime and dependency layout

```
fitgate/
  app/
    fetch.py      chunk.py      extract.py    anchor.py
    profile.py    rules.py      narrate.py    store.py
    state.py      schemas.py    taxonomy.py   web.py
  templates/
    review.html   shortlist.html
  tests/
    test_anchor.py  test_rules.py  test_extract.py
    test_state.py   test_store.py
    fixtures/       devpost_like.md  eu_grant_like.md  no_eligibility_section.md
  data/           gitignored
    raw/          shortlist.jsonl   runs.jsonl
  .env            keys, never committed
  .env.example    empty values, comments only
  profile.yaml    from profile.example.yaml
  docs/           design spec, disclosure, diagrams, submission copy
  prompts/        build brief for a repo agent, and the M0-M6 chat prompts for AI Studio
  scripts/        check_prompt_sync.py, the guard that keeps those two in agreement
```

Stack: Python 3.11, FastAPI, Jinja2, pydantic, httpx, beautifulsoup4, pytest. One process,
`uvicorn app.web:app`, no database server, no queue, no agent framework.

## 5. Excalidraw version for the submission page

Judges skim the image before they read anything. Build it as one landscape frame, about
1600x900, left to right in five columns, and keep these four things:

1. Column 1: **URL** and the fetch box, with the two fallbacks written as small labels on
   arrows, so the resilience is visible without a paragraph.
2. Column 2: **LLM call 1**, colour-coded, with `12 fields + quote + chunk_id` written inside.
3. Column 3: **anchor.py** drawn as a checkpoint gate, with a red dead-end arrow labelled
   `quote not in source -> value withheld`. This is the visual thesis of the project; give it
   the most space.
4. Column 4: the **human review box**, visually heavier than anything else, amber fill,
   labelled with the four controls and the words `verdict is not computed yet`.
5. Column 5: **rules.py** in green with `deterministic, no LLM` inside, then **LLM call 2**
   labelled `sees confirmed facts only, not the page`, then the JSONL store.

Under the diagram, one line of legend: blue is a model call, green is deterministic code,
amber is a human decision. Add a small footnote box: `1 free-tier provider, no billing account,
~10.5k tokens per run, no paid API`.

Avoid the templated look: one accent colour plus one amber, a serif for the title, hand-drawn
arrows, no drop shadows or rounded cards.

## 6. One-paragraph diagram description for the Devpost page

FitGate is a five-stage pipeline: fetch a listing, chunk it, extract twelve structured fields
with a verbatim quote each from a free-tier model, then verify every quote against the source
text with exact substring matching so anything unfindable is withheld instead of guessed. The
founder confirms or corrects that evidence in a review screen, and only then does a
deterministic rules engine apply six eligibility gates and a four-dimension weighted score.
A second model call writes the rationale, and it receives only the confirmed facts table, never
the raw page. The result is appended to a local JSONL shortlist with a full audit trace of which
provider and model ran, how many tokens it took, and what the human decided. Two model calls,
no agent framework, and no action taken outside the tool.
