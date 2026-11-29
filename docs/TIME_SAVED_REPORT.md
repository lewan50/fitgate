# Time-Saved Report

Challenge requirement: the task before and after the agent, with a measured or reasonably
estimated time saving.

Rule of this document: **measured numbers get an `M` marker, estimates get an `E` marker.** No
figure here is presented as measured unless the log supports it. Section 4 is the protocol that
turns the `E` markers into `M` markers; run it before the demo recording, not after.

---

## 1. The task, before

Screening one grant or hackathon listing by hand, for a founder or a two-to-four person
student team deciding whether to spend a weekend on it:

| Activity | Typical minutes | Marker |
|---|---|---|
| Read the page, including rules and FAQ sections | 6-12 | E |
| Hunt for eligibility specifics scattered through prose (age, enrolment, region, team size) | 4-10 | E |
| Re-read the deadline and confirm the timezone | 1-3 | E |
| Compare against the team's actual situation and argue it out | 3-8 | E |
| Note the decision somewhere findable later | 2-5 | E |
| Re-open the page because a detail was not written down | 2-6 | E |
| **Total per listing** | **18-44, call it 25-30 typical** | **E, pending M** |

The last row is the honest one. The re-read is what makes this chore expensive rather than
merely dull, and it is also the row that reveals the real problem: manual screening is not
slow because reading is slow, it is slow because reading does not persist.

## 2. The task, after

| Activity | Minutes | Marker |
|---|---|---|
| Paste URL, wait for extraction | 0.2-0.5 | E, pending M from `review_seconds` |
| Review evidence: scan twelve quotes, confirm the confirmed ones | 1.0-1.5 | E, pending M |
| Resolve `unverified` and `not_found` fields | 0.3-1.0 | E, pending M |
| Read the verdict, accept or override | 0.2-0.5 | E, pending M |
| Record is appended automatically, no separate note-taking | 0 | design |
| Re-check a previously screened listing later | 0 (it is in `shortlist.jsonl`) | design |
| **Total per listing** | **2-3** | **E, pending M** |

## 3. The saving

At 28 minutes before and 2.5 minutes after:

- **~25.5 minutes saved per listing, about 91% of the time.**
- Two minutes of that is a human reading quoted source text, which is the part that should
  not be removed. The saving comes from searching and note-taking, not from thinking.

Extrapolation, marked `E` until the log in `BASELINE_MEASUREMENT_LOG.csv` supplies more rows:

- A founder who screens **5 listings a week** recovers about **2.1 hours a week, roughly 21 hours
  a month** (`E`, from 5 x 25.5 min).
- A student team running a **focused search of 30 listings** before an application season gets
  back about **12.5 hours** (`E`, from 30 x 25.5 min).
- The whole HETIC build window is about 4.5 weeks, so the tool pays for its own construction time
  in screening work alone, before counting the applications not wasted on ineligible programmes.

Recompute these from the real log rather than trusting the arithmetic above:

```bash
python - <<'PY'
import csv, pathlib, statistics as st
rows = list(csv.DictReader(pathlib.Path("docs/BASELINE_MEASUREMENT_LOG.csv").read_text(encoding="utf-8").splitlines()))
rows = [r for r in rows if r["is_example"] == "no" and r["elapsed_minutes"]]
for method in ("manual", "tool"):
    vals = [float(r["elapsed_minutes"]) for r in rows if r["method"] == method]
    if vals:
        print(f"{method:<7} n={len(vals)} mean={st.mean(vals):.1f} min  max={max(vals):.1f}")
if any(r["method"] == "manual" for r in rows) and any(r["method"] == "tool" for r in rows):
    m = st.mean([float(r["elapsed_minutes"]) for r in rows if r["method"] == "manual"])
    t = st.mean([float(r["elapsed_minutes"]) for r in rows if r["method"] == "tool"])
    print(f"saved per listing: {m - t:.1f} min ({(m - t) / m * 100:.0f}%)")
PY
```

## 4. Measurement protocol (do this before the demo, it takes 40 minutes)

The number is worth more if it is real, and it is cheap to make real.

1. Pick **4 listings you genuinely need to screen** (one is this HETIC page).
2. For each, screen it **by hand with a stopwatch**, in your normal way, and write the total
   into `BASELINE_MEASUREMENT_LOG.csv`. Note where you got stuck and whether you had to
   re-open the page. Do this on paper or a second browser tab, not with the tool.
3. Build the tool. Screen **the same 4 listings** with it and log the tool-measured
   `review_seconds` from the audit record, plus a stopwatch value for total wall-clock time
   including the fetch wait.
4. Report the mean of both sets in section 1 and 2, replacing the estimates. Keep the
   individual rows in the appendix so a judge can see the spread rather than one clean mean.

Two honest footnotes to include if they turn out true:
- The first tool run includes setup time (keys, profile). Report it separately; do not hide it
  in the mean.
- If a listing produces many `unverified` fields, review time rises. That is the correct
  behaviour and worth showing, not averaging away.

## 5. Why the saving is credible and where it is thin

Credible: the automated steps are search, cross-referencing and recording. Those are the
dominant cost in the before column and they are objectively gone. The evidence-reading step is
kept, and the after column still pays for it.

Thin, and worth admitting in the video: the before numbers are self-reported by people who
built the tool, on a small sample of four. Nobody is timing a control group. If a judge asks,
the answer is that the sample is small and the effect is large enough that the direction
survives the sample size, but a 20-listing study across a few teams would be the real result.

## 6. Non-time effects worth one line each

- Decisions become reviewable: a shortlist entry names the quote it was based on, so a verdict
  from three weeks ago can be re-checked when the founder's situation changes.
- Consistency: the same twelve fields are asked of every listing, which is not true of manual
  reading and is the reason two hand-screened listings are hard to compare.
- Fewer wasted applications: a missed eligibility line costs a completed application and a
  weekend. On that frame the value is not time but avoided loss, and one prevented rejected
  submission pays for the whole exercise. Do not claim a number for it unless you have one.
