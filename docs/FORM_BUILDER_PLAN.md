# Form Builder Plan: Google-Forms-style builder for CHT

**Goal:** a non-technical staff member can create or change an assessment form,
including its **scoring**, in a visual builder and get it onto the live CHT
server safely. Nobody edits `.xlsx` files, types formulas or runs `cht-conf`.

**Constraints:** this is healthcare, so every change is tested, reviewed,
versioned and reversible. The live CHT stack (offline sync, tasks, targets,
patched reports/print/exports) does not change.

**Status (2026-11-19):** the builder is in `form-builder/` (see its README) and served by the exports service. Tested locally against a stand-in CouchDB; not yet on a real CHT server.

**Decision (2026-11-19):** fork [Form Forge](https://github.com/punkch/form-forge)
(MIT) and add CHT support, scoring and a "Publish to CHT" flow. The week-1
trial worked (see [FORM_FORGE_EVALUATION.md](FORM_FORGE_EVALUATION.md)).

---

## 1. Why Form Forge

CHT renders forms with Enketo, which only reads ODK XForms, normally made from
XLSForm. Any builder has to produce that, or CHT's form engine would need
rewriting.

| Option | Verdict |
|---|---|
| **Form Forge (fork)** | Visual builder, runs entirely in the browser (never touches patient data), XLSForm/XForm engine that kept all ~490 of our scoring rows byte-identical. MIT licence. **Chosen** |
| KoboToolbox formbuilder | No real scoring (typed formulas) and a heavy server (~4 GB RAM). Rejected |
| Build from scratch | 5–7+ weeks, and we'd own every XLSForm edge case. Rejected |
| SurveyJS / Form.io | Don't output XForms, and the SurveyJS builder is paid. Rejected |
| ODK Build | Archived 2023. Rejected |
| Dimagi Vellum | No clear licence, tied to CommCare. Rejected |

Risk: upstream is one maintainer with AI-generated code. We own the fork, and
every output is checked by CHT's converter and our score tests (§4) before it
reaches patients, so a bug in the builder cannot silently reach production.

## 2. How staff will use it

1. Open the builder and create a form or open an existing one.
2. Add questions, answers and sections, and set skip logic with dropdowns.
3. Give each answer **points**, like Google Forms quiz mode.
4. Click **Add score**, tick the questions that count, and set result bands
   (e.g. 0 Minimal, 5 Mild, 10 Moderate…). The total and the band show at the
   end of the form, live in the preview.
5. Write **test cases**: "these answers → this score".
6. **Publish to CHT:** tests run, the form goes to the test server, a second
   (clinical) person approves, then it goes live. Every version is saved and
   can be rolled back.

## 3. How scoring works (built in the trial)

- Points are stored on each answer in the XLSForm `points` column.
- A score is a calculation whose `score` column holds its settings: title,
  questions, bands. Two helper rows follow it: `<score>_band` (the result
  text) and `<score>_result` (the on-screen note).
- `src/core/scoring` generates every formula from that, and regenerates them
  on every edit:
  - single choice: `if(${q} = '1', 1, if(${q} = '2', 2, …0))`
  - multiple choice: the sum of the ticked answers' points
  - number question: its value, blank counts as 0
  - bands: nested `if(${score} >= 20, 'Severe', …)`
- This rules out the bugs in `SCORING_AUDIT.md`: scores are always numbers
  (never "true"/"false" text), scoring runs in hidden rows (so it can't wipe
  answers on edit), and unanswered or "Not completed" answers count as 0
  unless they're given points.
- Reverse-scored items need no special option: give their answers reversed
  points.

## 4. Safety gates

- **Score tests are mandatory.** A scored form with no test cases, or with
  failing ones, cannot be published. Tests run in CHT 5.3's real form engine
  (`tests/forms` harness).
- **CHT's own converter** (`cht-conf convert-app-forms`) must accept the form.
- **Test server first**, with sample data (`load_sample_data.py`).
- **Two people:** the designer can't approve their own change.
- **Saved reports are protected:** renaming or removing a field that existing
  reports use is blocked, and `report_display` / exports are regenerated
  (`gen_report_config.py`).
- **Version history and rollback:** every publish is a git commit (xlsx +
  generated xml + approver). Back up before deploy (`backup_raw.py`).
- **Self-hosted:** the builder is static files served from our own server
  behind the existing nginx/TLS. Forms live in the browser until published.
  No third-party service.

## 5. Phases

| Phase | Work | Status / est. |
|---|---|---|
| 1. Trial | CHT types, duplicate-name rule, points, Add score, scoring panel; PHQ-9 checked against live form | ✅ done 2026-11-19 |
| 2. Scoring v2 | Bonus rules (e.g. +1 if education ≤ 12 yrs), sub-scores and scores built from other scores, per-score "not scored" handling, test-case editor in the UI | 1.5–2 wks |
| 3. CHT polish | "Link to participant" button, inputs block folded, live CHT forms open and re-convert with 0 differences (19/19) | ✅ done 2026-11-19 |
| 4. Publish to CHT | Builder at `/exports/builder/` (CHT-admin login); Open from CHT + Publish to CHT through the forms panel's checks/review/history. Still to do: second-person approval, test-case editor | ✅ core done 2026-11-19; approval 3–5 days |
| 5. Pilot | One staff member builds a new scale end to end; fix what confuses them | 1 wk |
| 6. Migrate forms | PHQ-9, GDS-15, AD8, COG-5 first, then MoCA variants. DDST/DST/Vineland (age-dependent scoring) later | ongoing |

## 6. Decisions needed

1. Who gives **clinical sign-off** on form changes?
2. Which **server** can host the test CHT + the builder?
3. Where should the Form Forge fork live (your GitHub or the Satoru org)?
