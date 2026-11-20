# Project plan - Track 7: An imaging research collection

Team: Αλέξανδρος Κυριακίδης, Βλάσης Παπαδόπουλος, Πελοπίδας Ντόλας

## Question

What does a lung texture study on adult chest CT actually need from the images, and how much re-identification risk do we take on by keeping it?

The study we picked: a research group wants to compare lung texture on chest CT between smokers and non-smokers. They need chest CT with correct HU values, and for each patient their age, sex and smoking status. More details are in purpose.md.

## What we have done so far

We wrote the study purpose and the inclusion rule (purpose.md). Then we wrote src/curate.py, which goes through the Lab 4 archive and applies the rule. We keep 47 of the 84 images, which is 4 chest CT series from 3 patients. The reason for every file is in outputs/manifest.csv, and curation_log.md has what we decided for each of the 13 defects.

We also checked that air reads around -1000 HU in every CT series. S8 was missing its RescaleIntercept, so we put it back.

Orthanc is running locally (we used the orthancteam/orthanc image because the course one doesn't run on ARM). Nothing is uploaded yet.

## Who does what

- Αλέξανδρος (A): curation. Purpose, inclusion rule, manifest, curation log and air check. Also writes R2.
- Βλάσης (B): de-identification. Profile, new UIDs, pseudonyms, date shift, burned-in text, leak scan and shape attack. Also writes R1.
- Πελοπίδας (C): serving. Upload to Orthanc, QIDO checks, FHIR index and the clinical file. Also writes R3.

We write R4 together and check each other's work every week.

## Timeline

- By 20 Nov: this plan, plus the purpose, rule, manifest and curation log (done).
- 23 Nov - 4 Dec: everyone does Lab 5 (due 4 Dec). De-identification, then upload the de-identified files and check them with QIDO. R1 draft after Week 10, R2 after Week 11.
- 7 - 13 Dec: FHIR index, clinical file, shape attack, R1-R4, report and slides. R3 after Week 12. Run check_project.py before submitting.
- 14 or 16 Dec: presentation.

## What we'll measure

- How many images, series, studies and patients we keep, and why the rest were dropped.
- Air before and after the fix, and again on what Orthanc sends back (our "going further" part).
- A leak scan to check nothing identifying is left.
- The shape attack from Lab 5. The brief says it matched 7 of 10 studies there. We'll run it on our collection, try one change to lower that, and see what it costs the study.

## Risks

- 3 patients is very small. It's fine for testing the pipeline but can't answer the question.
- We chose 2D. If the group needs 3D, two series go and we're left with one patient.
- None of us has done Lab 5 yet, and the de-identification and shape attack build on it. Lab 5 is individual, so each of us only reuses our own code.
