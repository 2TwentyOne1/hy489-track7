# PLAN · Track 7 · An imaging research collection

Group: [group name] · Members: Alexander Kyriakidis (5435), [name], [name]

## Our question

**Which attributes does a lung texture study on adult chest CT actually need, and what does keeping them cost in re-identification risk?**

The study: a research group wants to see whether lung texture on chest CT differs between smokers and non-smokers. They need HU-calibrated axial chest CT, plus age, sex and smoking status for each patient. Full text in `purpose.md`.

## Where we are (19 Nov)

- Purpose and inclusion rule written (`purpose.md`).
- Inventory and rule run on the whole archive (`src/curate.py`). 47 of 84 instances kept: 4 chest CT series from 3 patients.
- Manifest of every file with its decision and reason (`outputs/manifest.csv`).
- First curation log with a decision for all 13 defects (`curation_log.md`).
- Air checked on every CT series. One series (S8) needed its RescaleIntercept put back.
- Orthanc running locally from the Week 4 compose file (we had to switch to the `orthancteam/orthanc` image for ARM laptops). Nothing uploaded yet, on purpose.

## Who does what

| | Package | Produces |
|---|---|---|
| A · [name] | Curation: purpose, rule, manifest, curation log, air check | purpose.md, manifest.csv, curation_log.md |
| B · [name] | De-identification: profile from PS3.15 Annex E, UID remap, keyed pseudonyms, per-patient date shift, burned-in text, leak scan, shape attack | profile.csv, deidentify.py, leak scan, attack result |
| C · [name] | Serving and clinical: Orthanc + STOW-RS, QIDO-RS checks, FHIR ImagingStudy, clinical.csv through the pseudonym | serve/, QIDO check, fhir/, clinical.csv |

The regulatory parts: R1 by B, R2 by A, R3 by C, R4 by all three. All of us review each other's work every week, and everyone has to be able to explain every part.

## Timeline

| When | What |
|---|---|
| by 20 Nov | This plan in. Purpose, rule, manifest and curation log v1 done. |
| 23 Nov – 4 Dec | B writes the profile and the de-identification. C uploads only the de-identified files and checks them with QIDO. R1 draft after Week 10, R2 draft after Week 11. |
| 7 – 13 Dec | FHIR index, clinical file, shape attack rerun, R1–R4, report and slides. R3 after Week 12. Run check_project.py. |
| 14 or 16 Dec | Presentation. Two rehearsals with a clock before that. |

## What we'll measure

- How many instances, series, studies and patients are kept, and why each excluded one went.
- Air before and after repair on every kept series. Later, the same check on what Orthanc sends back over WADO-RS (our "going further" item).
- The leak scan: zero hits on every attribute, private tags included, plus a look at the pixels.
- The Lab 5 shape attack on our collection. Lab 5 matched 7 of 10 studies. We expect fewer, because curation already drops series that made studies stand out. We'll try one more change and say what it costs the study.

## Risks we already know about

- **Tiny collection.** 3 patients is enough to test the pipeline but can't answer the research question. We'll say that plainly.
- **2D vs 3D.** If the analysis had to be 3D, S2 and S9 would go, leaving one patient.
- **Uploading the wrong thing.** Orthanc keeps everything it gets. Only files from the de-identified folder get uploaded, and the leak scan runs before any upload.
- **Lab 5 code.** Lab 5 is individual. Each of us only reuses our own code, and it goes in CONTRIBUTIONS.md.
