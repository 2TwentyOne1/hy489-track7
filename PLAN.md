# Plan · Track 7 · An imaging research collection

Αλέξανδρος Κυριακίδης, Βλάσης Παπαδόπουλος, Πελοπίδας Ντόλας

## Our question

**What does a lung texture study on adult chest CT really need from the images, and how much re-identification risk do we take on by keeping it?**

A research group wants to compare lung texture on chest CT between smokers and non-smokers. For that they need chest CT with correct HU values, plus each patient's age, sex and smoking status. The details are in `purpose.md`.

## Done so far (20 Nov)

- We wrote the study purpose and the rule for what gets in (`purpose.md`).
- `src/curate.py` runs the rule over the whole archive. We keep 47 of the 84 images: 4 chest CT series from 3 patients.
- `outputs/manifest.csv` lists every file, whether we kept it, and why.
- `curation_log.md` says what we did about each of the 13 defects.
- We checked that air reads about -1000 HU in every CT series. One series (S8) was missing its RescaleIntercept, so we put it back.
- Orthanc runs locally. We switched to the `orthancteam/orthanc` image because the course one doesn't run on ARM laptops. Nothing is uploaded yet, on purpose.

## Who does what

| | Package | Hands in |
|---|---|---|
| A · Αλέξανδρος Κυριακίδης | Curation: purpose, rule, manifest, curation log, air check | purpose.md, manifest.csv, curation_log.md |
| B · Βλάσης Παπαδόπουλος | De-identification: profile, new UIDs, pseudonyms, date shift, burned-in text, leak scan, shape attack | profile.csv, deidentify.py, leak scan, attack result |
| C · Πελοπίδας Ντόλας | Serving: upload to Orthanc, QIDO checks, FHIR index, clinical file | serve/, fhir/, clinical.csv |

Βλάσης writes R1, Αλέξανδρος writes R2, Πελοπίδας writes R3, and we write R4 together. We review each other's work every week, so any of us can explain any part.

## Timeline

| When | What |
|---|---|
| 20 Nov | This plan. Purpose, rule, manifest and curation log v1 done. |
| 23 Nov – 4 Dec | De-identification. Upload only the de-identified files and check them with QIDO. R1 draft after Week 10, R2 after Week 11. |
| 7 – 13 Dec | FHIR index, clinical file, shape attack rerun, R1–R4, report and slides. R3 after Week 12. Run check_project.py. |
| 14 or 16 Dec | Presentation, after two timed run-throughs. |

## What we'll measure

- How many images, series, studies and patients we keep, and why each dropped one went.
- Air before and after the fix, then again on what Orthanc sends back (our "going further" item).
- The leak scan: nothing identifying left in any tag, private tags included, and nothing in the pixels.
- The Lab 5 shape attack. In Lab 5 it matched 7 of 10 studies. We expect fewer, since curation already drops the odd series that made studies stand out. We'll also try one extra change and see what it costs the study.

## Risks

- **3 patients is tiny.** Enough to test the pipeline, not enough to answer the question. We'll say so.
- **2D vs 3D.** We chose 2D. If the group needs 3D, two series go and only one patient is left.
- **Uploading the wrong files.** Orthanc keeps whatever it gets. We only upload from the de-identified folder, after the leak scan.
- **Lab 5 code.** Lab 5 was individual, so each of us only reuses our own code, and we list it in CONTRIBUTIONS.md.
