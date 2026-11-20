# Project plan - Track 7: An imaging research collection

Team: Αλέξανδρος Κυριακίδης, Βλάσης Παπαδόπουλος, Πελοπίδας Ντόλας

## Question

What does a lung texture study on adult chest CT actually need from the images, and how much re-identification risk do we take on by keeping it?

The study we picked: a research group wants to compare lung texture on chest CT between smokers and non-smokers. They need chest CT with correct HU values, and for each patient their age, sex and smoking status. More details are in purpose.md.

## What we have done so far

We wrote the study purpose and the inclusion rule (purpose.md). Then we wrote src/curate.py, which goes through the whole Lab 4 archive and applies the rule. We keep 47 of the 84 images, which is 4 chest CT series from 3 patients. Every file, and the reason we kept or dropped it, is in outputs/manifest.csv. curation_log.md has what we decided for each of the 13 defects.

We also checked that air reads around -1000 HU in every CT series. S8 was missing its RescaleIntercept, so we put it back (-1024).

Orthanc is running locally. We used the orthancteam/orthanc image instead of the course one, because the course one doesn't run on ARM laptops. We haven't uploaded anything yet on purpose, since only de-identified files should go on the server.

## Who does what

- Αλέξανδρος (A): curation. Purpose, inclusion rule, manifest, curation log and the air check. Also writes R2.
- Βλάσης (B): de-identification. The profile, new UIDs, pseudonyms, date shift, burned-in text, the leak scan and the shape attack. Also writes R1.
- Πελοπίδας (C): serving. Uploading to Orthanc, QIDO checks, the FHIR index and the clinical file. Also writes R3.

We write R4 together. We'll go over each other's work every week so that everyone can explain every part.

## Timeline

- By 20 Nov: this plan, plus the purpose, rule, manifest and curation log (done).
- 23 Nov - 4 Dec: de-identification, then upload only the de-identified files and check them with QIDO. R1 draft after Week 10, R2 after Week 11.
- 7 - 13 Dec: FHIR index, clinical file, rerun the shape attack, R1-R4, report and slides. R3 after Week 12. Run check_project.py before submitting.
- 14 or 16 Dec: presentation. We'll do two timed run-throughs before it.

## What we'll measure

- How many images, series, studies and patients we keep, and why each one was dropped.
- Air before and after the fix, and again on what Orthanc sends back. This is our "going further" part.
- A leak scan, to make sure nothing identifying is left in any tag (private ones too) or in the pixels.
- The Lab 5 shape attack on our collection. In Lab 5 it matched 7 out of 10 studies. We think it will match fewer now, because curation already removes the odd series that made studies stand out. We'll also try one extra change and see what it costs the study.

## Risks

- 3 patients is very small. It's enough to test the pipeline but not to answer the question, and we'll say that.
- We chose 2D. If the group needs 3D, two series have to go and we're left with one patient.
- Orthanc keeps whatever you send it, so uploading the wrong files would be bad. We only upload from the de-identified folder, after the leak scan.
- Lab 5 was individual, so each of us only reuses our own Lab 5 code, and we write that down in CONTRIBUTIONS.md.
