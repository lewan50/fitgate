# Demo video script (target 2:50, hard cap 3:00)

Requirements it has to satisfy: shows a complete run, includes the human checkpoint, English
audio or subtitles, hosted on YouTube or Vimeo. Record the screen at 1920x1080 minimum, and
record two takes plus the fallback below.

Preparation before pressing record:
- Kill notifications, hide the taskbar, use a light-theme browser and a dark editor, or the
  reverse — but pick one and stay in it.
- Have `data/shortlist.jsonl` already containing two earlier runs so the tool looks used,
  not empty.
- Pre-fetch the demo page once so the Jina call is warm and the wait on screen is short.
- Have the terminal already open in the repo with `uvicorn` started off-camera.
- Zoom the browser to 125%. Judges watch on phones.

---

## Shot list

| Time | Shot | What is on screen | What you say |
|---|---|---|---|
| 0:00-0:15 | Title, then a real listing page | HETIC rules page, 500 lines of prose | "Founders have to read a page like this to decide whether a week of work is worth it. The expensive part isn't reading. It's being wrong about one line." |
| 0:15-0:30 | The problem made concrete | Ctrl-F for "eligible", three scattered hits | "Age, enrolment, region, team size, deadline, cost — six rules in six places, and you merge them in your head." |
| 0:30-0:45 | Terminal: one command to start | `uvicorn app.web:app` then the browser opening | "Everything runs locally on free model tiers. One command, clone the repo." |
| 0:45-1:05 | Paste URL, extraction runs | The URL box, then a visible progress state naming the provider | "It fetches the page, chunks it, and asks a model for twelve structured fields. Each one has to carry the sentence it came from." |
| 1:05-1:40 | **The anchor result** | Evidence table. Point at one `unverified` row with the fabricated quote shown under the real text | "Here the model claimed the competition is open worldwide and quoted a sentence. That sentence is not in the page. The code checked, so the value is withheld. This is the difference between a citation and a decoration." |
| 1:40-2:10 | **Human checkpoint** | Cursor confirming four fields, marking one wrong, editing one value, supplying a `not_found` field | "Before any verdict exists, I decide what's true. The rules engine has not run yet. It only consumes fields I confirmed." |
| 2:10-2:25 | Finalise, verdict appears | Score band, gates, reasons each naming a field | "Now the arithmetic. Six hard gates, four weighted dimensions, all of it plain Python — no model involved, so you can read the score and recompute it." |
| 2:25-2:40 | Rationale and counter-argument | Narrated paragraph including the risks line, then the shortlist page with the audit columns | "The model's second job is to argue with me. Note the provider, the model, and the token count in the record. About ten thousand tokens per listing, all free tier." |
| 2:40-2:50 | Close | Shortlist with several entries, one card each for the four rubric lines | "Twenty-five minutes of searching and note-taking becomes two minutes of reading quotes. It never applies for anything. That part stays yours." |

## The four things that must visibly happen

1. A URL goes in and a verdict comes out. (complete run)
2. The `unverified` field appears and is explained. (reasoning and sources)
3. The human confirms, corrects and supplies facts **before** the verdict renders. (checkpoint)
4. The provider, model and token count are visible. (Equal Access policy)

If you lose one, the submission is non-compliant, not just weaker. The checkpoint is the one
judges are instructed to look for.

## Fallback take (record it anyway, same session)

Quota or network failure during recording is the realistic disaster. Pre-record a clean run
with the narration muted, so the worst case is: play the recorded run, and speak over it live.
Also keep one screenshot of the review UI mid-checkpoint in the deck, so the checkpoint
survives even a total video failure.

## Editing notes

- No music under the voice. If anything, only under the 15-second title.
- Cut the fetch wait down to under 3 seconds. Do not perform a 20-second pause to look real.
  Expect a genuine 20-60 second wait at 0:45-1:05: `gemini-4-hydrogen` is a reasoning model, so
  plan to time-lapse or jump-cut that stretch rather than sit through it, and keep the provider and
  model name visible while you do.
- Caption the video; judges watch it on a phone with sound off, and it costs nothing.
- End card: repo URL, one line naming the single provider (`Google AI Studio, free tier`) and the words `no paid API plans, no billing account`.
- Keep the total under 3:00 including the end card. Devpost is literal about caps.

## What to say if a judge asks during the live demo

| Likely question | One-line answer |
|---|---|
| "Why not just use a bigger model?" | "Because the policy says free-only, and because the guarantee comes from substring matching, not from model quality." |
| "What if the model quotes accurately but reads the sentence wrong?" | "Then the human sees the sentence and catches it. That's what the checkpoint is for." |
| "Can the checkpoint be skipped?" | "No. That transition is illegal in the state machine and there's a test named for it." |
| "What's the failure rate?" | Show the `marked_wrong` counts from `runs.jsonl` rather than a claimed percentage. |
| "Why not auto-apply?" | "The moment it acts on the world, a wrong extraction becomes a real cost instead of an annoying error." |
| "Why only one provider?" | "One free key and one quota is what a judge can reproduce. The cost is no cross-provider failover, so the fallback is per-model and the manual entry path exists." |
| "Is your AI Studio account paid?" | Show the Projects page: the offered action is Set up billing, which proves no billing account is linked. |
