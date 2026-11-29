# Devpost project page (English)

The project page must be in English; detailed docs may be French with an English summary. This
is the page copy, ready to paste. Replace everything in `angle brackets`.

Do not publish until the claims here have been checked against the built app. Three of them are
numbers that currently come from the design, not from a run.

---

## Title

**FitGate** — an agent that reads grant and hackathon listings for you, and refuses to claim
anything it cannot quote

Subtitle: One URL in. Twelve facts, each with its source sentence. A human decides. ~25 minutes
of eligibility triage becomes ~2.

## The problem

Every early-stage founder has the same pile: grants, hackathons, calls, accelerator programmes.
Each one needs the same six facts before you can decide whether it is worth a weekend. Who may
apply. Minimum age. Enrolment. Team size. Region. Deadline and cost.

Those are scattered across a long page in prose written by a different organiser each time.
Reading it is not the expensive part. The expensive part is that reading does not persist, and
that you merge "open to students worldwide" with a sentence three paragraphs later that says
something else. Founders lose weekends to applications that were never going to qualify.

## What the agent does

1. Takes a listing URL, renders the page to markdown, splits it into numbered chunks.
2. Makes **one** model call asking for twelve structured fields. Each field must carry the
   verbatim sentence it came from and the chunk it was found in.
3. **Verifies every quote in code.** The returned sentence is normalised and checked as an
   exact substring of the source chunk. A match means `verified`. No match means the value is
   **withheld** and shown as `unverified`. It is never defaulted and never quietly kept.
4. Stops, and hands you the evidence.
5. After your decisions, a **deterministic** rules engine applies six eligibility gates and a
   four-dimension weighted score. No model touches the arithmetic.
6. Makes a **second** model call for the written rationale. That call receives only the
   confirmed facts table, not the page, so the prose cannot introduce new claims.
7. Appends the verdict, your decisions, and the audit trace to a local JSONL shortlist.

It does not submit applications, send emails, or act outside your machine.

## The human checkpoint

The gate is placed **before the verdict is computed**, not after it is presented. You are asked
to rule on evidence, not to approve a conclusion.

For each field you can: confirm it, mark it wrong, edit the value while the agent's quote stays
visible beside it, or supply the sentence yourself if the agent found nothing. `Finalise` stays
disabled while a field is unverified. The state transition that would skip you is illegal and
covered by a test named `test_checkpoint_cannot_be_skipped`.

Why it sits there: a confident score is easy to rubber-stamp, and a verdict built on a misread
eligibility line is exactly the failure this tool exists to prevent. The tool's job is to make
the page small and checkable. Deciding what it means for your team is a person's job.

## Architecture

See `docs/ARCHITECTURE.md` for the Mermaid sources and the Excalidraw layout notes. Five stages,
two model calls, three deterministic checks, one human decision. Embed the exported diagram as
`![FitGate architecture](docs/architecture.png)`.

## Equal Access AI compliance

All runtime inference uses one free-to-access provider on its unbilled free tier, with no paid
credits, paid API plans or premium subscriptions at any point:

| Provider | Plan | Model | Role |
|---|---|---|---|
| Google AI Studio | Free tier, Standard inference, no billing account linked | `gemini-4-hydrogen`, fallback `gemini-3.5-flash-lite` | Extraction, then rationale generation |

**~10,500 tokens and 2 model calls per opportunity screened.** The rules engine, the citation check
and the scoring are Python with no inference at all. Jina Reader's free endpoint renders pages.
Rate limits are issued per model, so the fallback absorbs traffic after the primary's daily cap is
spent; that is the resilience kept when cross-provider failover is dropped.

OpenRouter, Groq and Hugging Face are **not used**. The first two were part of an earlier
three-provider design and were removed so a judge reproduces the whole thing with one free key and
one quota to watch. Hugging Face was never adopted, because an unauthenticated free endpoint does not
guarantee a specific model and the run would stop being reproducible.

AI tools helped write this project, including Google AI Studio chat for implementation and Qoder for
the design spec and submission documents. Qoder's quota came from included access plus reward-claimed
credits, nothing purchased. None of them run inside the agent. Full breakdown in
`docs/AI_DISCLOSURE.md`.

No API keys or credentials are committed anywhere: keys live in a gitignored `.env`, and the
browser never receives one.

## Time saved

Manual screening of one listing: about 28 minutes, dominated by hunting for rules in prose,
re-opening the page, and writing the decision down somewhere. With FitGate: about 2.5 minutes,
and almost all of it is a human reading quoted source text.

`docs/TIME_SAVED_REPORT.md` has the before/after breakdown, the split between measured and
estimated figures, and the raw log in `docs/BASELINE_MEASUREMENT_LOG.csv`.

## Try it (free)

```bash
git clone https://github.com/lewan50/fitgate.git
cd fitgate
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
cp .env.example .env        # add your own free AI Studio key, or use the manual-entry mode
cp profile.example.yaml profile.yaml
pytest                      # offline, no keys and no network needed
uvicorn app.web:app --reload
```

Open http://127.0.0.1:8000, paste a listing URL, and review the evidence. Then look at
`data/shortlist.jsonl` to see the audit record, including which provider ran and how many tokens
it cost. A Dockerfile is included for one-command setup, and the test suite runs without any key
if you would rather read the logic than call a model.

## Responsible AI

Inputs are a public listing URL and a local synthetic profile of coarse criteria. No third-party
personal data, no CVs, no contact details, no telemetry, nothing stored off your machine.

The bias we would most like a judge to push back on: pages that are well written in English
produce more verified fields and therefore higher scores, so thin documentation from a small
organiser can be read as low fit. That is a real failure mode, and it is written up with the
others in `docs/RESPONSIBLE_AI.md`, along with the eligibility gates encoding assumptions about
money and mobility.

## Known limitations

- Twelve fixed fields. It will not tell you what a programme is quietly hoping for.
- Needs a listing that states its rules in text. PDFs and images are out.
- The score is a rubric, not a truth. Bands and per-field reasons are shown next to the number.
- Free tiers are finite and their limits move. Failover, explicit quota banners, and a manual
  entry path exist because of that, not despite it.
- If you confirm a wrong extraction, the verdict is confidently wrong, and the record shows a
  human confirmed it. That is the intended place for responsibility to sit.

## Stack

Python 3.11, FastAPI, Jinja2, pydantic, httpx, beautifulsoup4, pytest. No agent framework, no
database server, no vector store. One process.

## What we would build next

Batch screening across a founder's shortlist, a PDF-capable fetch path, and a multilingual tag
taxonomy, in that order, because each of the three attacks a limitation we can already name.

---

## Metadata for the form

- Category: <pick the closest Devpost category offered, e.g. "Best Use of Open Source AI" or the
  challenge's own track>
- Team members: <2-4 names, each 18+ and currently enrolled in higher education>
- Thumbnail: the review UI with one `unverified` row visible. That image *is* the pitch; do not
  use a logo.
- Tags: `agents`, `open-weight`, `free-tier`, `human-in-the-loop`, `for-founders`, `local-first`
