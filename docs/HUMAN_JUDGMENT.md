# Human Judgment

Challenge requirement: what the agent does, what the human decides, and why.

---

## 1. The split

| Step | Agent | Human |
|---|---|---|
| Get the listing into readable text | does it | provides the URL |
| Pull the twelve decision fields out of prose | does it | none |
| Check that each claimed quote really exists in the source | does it mechanically | none |
| **Decide whether each extracted fact is true and read correctly** | proposes, with the quote visible | **decides** |
| Resolve anything the agent could not confirm | flags it | **decides** |
| Apply eligibility gates and compute the fit score | does it, after confirmation | none |
| **Accept the verdict, override it, or send it back** | none | **decides** |
| Write the shortlist record | does it | none |
| Apply to the grant, email the organiser, commit the calendar slot | never does it | **decides, entirely outside the tool** |

The agent produces a defensible reading of a page. A person decides what to do about it.

## 2. Where the checkpoint sits, and why there

The gate is placed **before the verdict is computed**, not after it is presented.

This is the design decision worth the most in the rubric. If the human only reviews a
finished score, they are reviewing the agent's conclusion, which is anchored to whatever the
model believed. Confirmation bias does the rest: a 78 with a confident paragraph is
comfortable to accept. Instead the human sees the raw evidence first:

```
deadline_utc        2026-12-18T16:00:00Z     chunk 2   [confirmed]
  quote: "Submission period: November 16, 2026, 9:00 AM to December 18, 2026, 5:00 PM (Europe/Paris time)"

eligibility_age_min 18                        chunk 3   [CONFIRM?]
  quote: "Participants must be at least 18 years old, or of legal age of majority in their country of residence"

eligibility_region  (unverified)              chunk --  [NO SOURCE FOUND]
  model said: "worldwide"
  model quote: "Open to participants around the globe"
  -> this sentence does not appear in chunk 3 or anywhere in the page. Value withheld.
```

The rules engine consumes only fields the human marked confirmed. So the arithmetic cannot
be built on a hallucination, and the reviewer is never asked to evaluate a conclusion they
did not see the inputs to.

The state machine enforces it. `ANCHORED -> FINALIZED` is an illegal transition and raises,
covered by `tests/test_state.py`. The checkpoint is not a UI convention; it is a structural
impossibility to skip.

## 3. What the human can actually change

Not a rubber stamp. Four real controls:

1. **Confirm** a field, promoting it into scoring.
2. **Mark wrong**, which forces a re-extraction note into the audit record and drops the field.
3. **Edit the value directly**, with the agent's quote kept alongside the corrected value so
   the disagreement is visible later. This matters because the founder is often right and the
   page is often badly written.
4. **Supply a missing fact** for a `not_found` field, by pasting the sentence themselves. A
   human-supplied quote is trusted and labelled `source: human`, which is honest bookkeeping
   rather than pretending everything came from the model.

`Finalise` stays disabled until every `unverified` field has a decision. That is the one
place the tool is mildly coercive, and it is intentional.

## 4. Why the machine decides some things and not others

Delegated to code, because it is mechanical and checkable: substring verification, gate
arithmetic, weighted scoring, deadline subtraction.

Kept human, because it is judgement: whether "currently enrolled in a higher-education
institution" includes someone with a deferral. That is a question about a person's life and a
programme's intent. A 70B model will answer it confidently and be wrong in a way that costs a
deadline. The tool surfaces the sentence and lets the founder decide, and records that they did.

Deliberately not automated at all: any action with an effect outside the tool. No application
is submitted, no email is sent, no calendar entry is written. Once a tool can act on the
world, a wrong extraction stops being an annoying error and starts being a real cost.

## 5. What the audit record proves

Each shortlist entry stores who decided what:

```json
{
  "human_decisions": {
    "eligibility_age_min": "confirmed",
    "eligibility_region": "corrected: 'worldwide except sanctioned regions'",
    "entry_cost": "marked_wrong_then_confirmed_after_recheck"
  },
  "unverified_at_review": 1,
  "verdict": "CONSIDER",
  "score": 61,
  "review_seconds": 94
}
```

Two things fall out of this for free. `review_seconds` is the measured after-time in
`TIME_SAVED_REPORT.md`. And a recurring pattern of `marked_wrong` on one field is direct
evidence of where the extraction is weak, which is a better failure story to present than a
claimed absence of failures.

## 6. Honest limitations of this design

- A founder in a hurry can still click through the confirmations. The design makes skipping
  impossible and careless skipping visible; it cannot make it unpleasant.
- Confirming twelve fields takes two minutes, which is real friction. The trade was made
  because the whole value proposition is not being wrong about eligibility.
- Fields the model never attempts (`not_found`) are invisible unless the human knows to look.
  The UI therefore shows a fixed field list including the empty ones, not just what came back.
