# Responsible AI

Challenge requirement: data used, privacy, known limitations, bias and failure cases.

---

## 1. Data used

**Input**
- One public listing URL, supplied by the founder at run time.
- A local `profile.yaml` of screening criteria: age band, enrolment status, country, team
  size, weekly hours, stack, domains, travel budget, prize preference.
- The committed example profile is synthetic. No real founder's details ship in the repo.

**Generated**
- Page text cache (`data/raw/`), extraction results with quotes, verdicts, and run traces
  with provider, model, latency and token counts.

**Explicitly not collected**
- Names, emails, phone numbers, university identifiers, social accounts, CVs, transcripts.
- No cookies or analytics beyond FastAPI's own request log, which is disabled by default.
- No telemetry. Nothing leaves the machine except the fetch of the page being screened and
  one inference request to the provider the user configured.

## 2. Privacy

Everything runs locally. `data/` is gitignored; the repo ships only a synthetic example
shortlist. The only moment personal context exists in a request is the profile criteria sent
to the extraction model, and those are coarse bands (age band, not birth date; country code,
not address). The narration call deliberately receives only the confirmed facts table, which
reduces what is transmitted.

Users are told in the README exactly what leaves their machine, and with one provider there is no
route around it to disclose. Running this against a local open-weight model through Ollama is the
right answer for anyone who wants their criteria to stay offline, and the config keeps a provider
list so that would be an addition rather than a rewrite — but it is **not** implemented in this
build, so it is stated here as a limitation and not offered as an option.

**A consequence of the free-only policy that we are stating rather than omitting.** The Gemini
API's free tier documents that submitted content *is* used to improve Google products, and the
policy that grants the higher limits and turns training use off is a paid billing plan, which this
challenge prohibits at runtime. So the compliant configuration is the one where the provider may
learn from the traffic. That asymmetry is the reason the input surface is deliberately thin: a
public listing URL plus coarse, synthetic profile bands, with no names, contact details, CVs or
institutional identifiers anywhere in a request. It is also why a founder who wants contractual
assurance about their own data should run this against a local open-weight model instead — a provider
addition the config shape anticipates, and one this build does not ship.

## 3. GDPR posture

Relevant because the organiser processes participant data under GDPR and rule 4 forbids
processing third-party personal data without a legal basis.

- No third-party personal data is processed. Listing pages are public organisational
  communications; the tool reads eligibility rules, not applicant records.
- If a listing page contains named individuals (a judge list, a past winner), the tool has no
  reason to extract them and no field for them in the schema. The twelve field names are
  eligibility and logistics only.
- All storage is on the founder's own machine, under their control, deletable by removing
  `data/`.
- The demo dataset is synthetic. The team's own real screening data, if any, stays private.

## 4. Known limitations

| Limitation | Why it exists | What the design does |
|---|---|---|
| Only works on listings that state their rules in text | A page with eligibility in a PDF or an image yields nothing to anchor | `not_found` fields, and the verdict says which rules were unavailable |
| Client-side-only pages may return empty markdown | Jina covers most, not all | Fallback fetch, then manual paste. Never silent failure |
| Non-English listings are weaker | The tag taxonomy and the prompt are English-first | Recognised as bias, see below. French pages are tested as a fixture |
| Twelve fixed fields | An open schema invites invention | A fixed list keeps anchoring and tests honest; `other_hard_requirements` catches the rest |
| Fit is relative to one profile | Screening a listing for a different founder means a different verdict | The profile is versioned per record, so a verdict can be re-derived later |
| Free-tier quotas are finite and shifting | Platform policy, not our design | Per-model fallback, quota exhaustion surfaced in the UI with a manual entry path, per-run cost documented |
| One provider, so one way to stop | Deliberate simplification for judge reproducibility | The original three-provider router would have survived a project-level quota stop; this one does not, and that loss is accepted rather than hidden |
| A score of 61 invites false precision | Any weighted rubric produces a number that looks exact | Bands and reasons are shown alongside the number, and each reason names its field |

## 5. Bias

Named rather than dismissed, because this is a screening tool and screening is where bias does
its quietest damage.

1. **Language and geography.** English, well-designed pages are the easiest to read, so the
   tool systematically sees Anglophone and Western European programmes more clearly than
   others. A poorly documented opportunity from a smaller organiser produces more `not_found`
   fields and therefore more `WARN`s, which biases its score downward. That is a real
   failure mode: unclear writing being read as low fit.
2. **What counts as a hard gate encodes privilege.** Treating travel cost and entry fees as
   warnings rather than blocks is a choice favouring founders with money and mobility. A
   founder without a passport fails gates a founder with one never sees. The profile makes
   those assumptions explicit and editable so a user can disagree with them, and the README
   states that the default profile is not a neutral one.
3. **Prize money as a value signal.** `wants_prize_money` is in the default profile, which
   ranks unpaid but high-mentoring programmes below small-paid ones. Users can turn it off.
4. **Single-model extraction bias, sharpened by the one-provider decision.** Every run now reads the
   page through the same model family, so there is no second provider whose disagreement would hint at
   a misreading. A shared bias is invisible rather than merely unlikely to be caught. The countermeasure
   is structural, not model diversity: a claim has to survive exact-substring anchoring against the
   source text and then a human who reads the quote. Model diversity would have been a weaker check
   anyway, since these families are all English-heavy, and it would be misleading to claim its absence
   is neutral.
5. **Tag taxonomy.** The synonym map is a small hand-written list. Any domain not in it scores
   zero on domain fit, which reads as "not your field" when it means "not our vocabulary."

## 6. Failure cases

Concrete, and each one has a test or a UI state:

- **Plausible fabrication.** The model reports `eligibility_region: worldwide` with a quote it
  composed. Anchoring fails, the field goes `unverified`, the rules see no region data, and
  the region gate warns instead of passing.
- **Right value, paraphrased quote.** The model read correctly but rewrote the sentence.
  Anchoring fails. Cost: one human confirmation. Accepted, because a paraphrase that passes as
  a quote is exactly how confident errors travel.
- **Misassigned chunk.** Quote text exists in the page but the model pointed at the wrong
  chunk. Falls back to a page-wide check, and if the sentence appears twice with different
  meanings the field is flagged ambiguous rather than guessed.
- **Page with no eligibility section.** Produces many `not_found` fields. The verdict must read
  `insufficient information` and refuse `STRONG_FIT`. Tested by `no_eligibility_section.md`.
- **Deadline in a different timezone or written as "rolling".** `deadline_utc` may be wrong.
  The field is always displayed with its raw quote next to the parsed value so the human is
  comparing, not trusting.
- **Quota exhausted mid-demo.** Explicit banner, manual entry path, no silent switch to a paid
  model and no fabricated result.
- **Structural failure worth naming.** If the human confirms a wrong extraction, the tool
  produces a confidently wrong verdict and the audit record shows a human signed off on it.
  That is the correct place for responsibility to land, and it is why the tool stops at the
  shortlist rather than applying.

## 7. Intended use and boundaries

For a founder triaging opportunities they have already chosen to look at. Not an eligibility
authority: a programme's own rules and organisers decide who may apply, and the founder should
re-read the source page before acting on any verdict. Not for screening people. Nothing in
this tool should be pointed at other founders, applicants, or job candidates; the schema has
no fields for that and the design would need to be reconsidered entirely if it did.
