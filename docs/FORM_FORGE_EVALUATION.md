# Form Forge evaluation (2026-11-19)

Can [Form Forge](https://github.com/punkch/form-forge) (MIT, v1.0.2) be the
visual form builder for Satoru's CHT forms?

**Method:** every form in `forms/app/` (17 `.xlsx` and 19 live `.xml`) was
imported with Form Forge's own engine (`readXlsForm` / `parseXForm`) and
exported again (`writeXlsForm`). The originals and the round-tripped `.xlsx`
files were converted with CHT's converter (`cht-conf` 6.7.0, `xls2xform-medic`)
and compared cell by cell. Harness:
`~/work/EMRCHT/eval/form-forge/tests/unit/satoru-roundtrip.spec.ts`.

## Results

| Check | Result |
|---|---|
| Scoring formulas (`calculation`) | **Preserved exactly** in all 9 scored forms checked (PHQ-9, GDS-15, AD8, COG-5, MoCA, DDST, DST, Vineland, Stage 1), 0 changes across ~490 calculate rows |
| Skip logic (`relevant`), validation (`constraint`), `choice_filter`, `appearance` | Preserved exactly |
| `required` | `yes` written as `true()`, which means the same. Harmless |
| Telugu translations, images | Kept. Images must be uploaded into the builder separately |
| **CHT question types** `hidden`, `string`, `db:person`, `tel` | **Silently dropped** ("Unknown question type… row skipped"). Those are the `inputs` / `contact` rows that link a form to the participant (`_id`, name, DOB, sex, age…), 7–13 rows per form |
| Exported forms through CHT's converter | **All failed**: dropping those rows leaves empty groups, and pyxform crashes on them |
| Importing the live CHT `.xml` instead | Unusable: CHT's `inputs/meta` and repeated field names (`name`, `patient_id`) fail its validation |
| Scoring UI | None. Calculations are raw formula boxes, with some "calculation templates" |
| Project health | One maintainer, 4 GitHub stars, last commit 2026-08-05. The author calls it a proof of concept with "100% AI generated" code. MIT licence, so we can fork it |

## Verdict

**The engine is good; the CHT gaps are fixable; it can't be used as-is.**

The hard part, reading and writing XLSForm without corrupting logic, works:
none of our scoring or skip logic was changed. The failures all come from one
cause: it doesn't know CHT's extra question types. A fork needs:

1. **CHT types:** support `hidden`, `string`, `db:person`, `tel`, or better,
   hide the whole `inputs`/contact block from staff and have the publisher
   insert a standard one. Est. 2–4 days.
2. **Google-Forms-style scoring:** a points box per answer plus a scoring panel
   (totals, reverse items, bonuses, cut-off bands) that generates the
   calculate rows using our safe patterns (`SCORING_AUDIT.md`). Est. 1.5–2 wks.
3. **Publish to CHT:** convert with `cht-conf`, run scoring test cases, deploy
   to staging, approval, deploy to live, git commit. Est. 1–1.5 wks.

Total is about 3–4 weeks, which matches the earlier estimate. The risk is the
small upstream project. We'd own the fork either way, and every output is
checked by CHT's own converter and our tests before it reaches patients.

---

## Week-1 trial results (2026-11-19)

Fork: `~/work/EMRCHT/eval/form-forge`, branch `satoru-cht` (3 commits, not
pushed yet).

**1. CHT support.** Added `hidden`, `tel`, `db:person`, and read `string` as
text. Changed the duplicate-name check to pyxform's rule: the same name in
different groups is allowed unless `${name}` refers to it.

- Result: all **17/17** forms survive import → export and pass `cht-conf
  convert-app-forms`. Compared bind by bind and control by control against the
  originals, there are **0 meaningful differences**. The only change is an
  omitted `required="false()"`, which is the default anyway.

**2. Scoring.** Added a Points box on every answer, an **Add score** button,
and a Scoring panel (title, tick the questions, result bands, highest possible
score). Formulas are generated in `src/core/scoring` (16 unit tests).

**3. PHQ-9 check in CHT 5.3's real engine.** PHQ-9 was rebuilt with the
feature (points 0–3, "Not completed" codes worth nothing, Add score after
q9). Then the live form and the rebuilt one were filled with the same
answers. **43/43 cases match**:

- every cut-off: 4, 5, 9, 10, 14, 15, 19, 20, 27
- all "Not completed" codes, and mixes of codes and scores
- 30 random answer sets
- every band label is correct

The harness is `~/work/EMRCHT/eval/phq9-test/compare.spec.js`.

**4. Regression check.** All upstream tests pass (1,266 unit + 450
component), as do type check, lint and production build.

- Note: 63 tests fail on Node 26 *before and after* our change, because Node
  26's `localStorage` needs `--localstorage-file`. Run the tests with
  `NODE_OPTIONS=--localstorage-file=<file>` or on Node 22.

**Conclusion:** the fork is a sound base. Continue with phases 2–6 of
[FORM_BUILDER_PLAN.md](FORM_BUILDER_PLAN.md).
