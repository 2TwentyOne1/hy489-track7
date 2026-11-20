# Project plan - Track 7: An imaging research collection

Team: Αλέξανδρος Κυριακίδης, Βλάσης Παπαδόπουλος, Πελοπίδας Ντόλας

## Question

What does a lung texture study on adult chest CT need from the images, and how much re-identification risk comes with keeping it?

The study: compare lung texture on chest CT between smokers and non-smokers. It needs chest CT with correct HU, plus age, sex and smoking status. Details in purpose.md.

## Done so far

- Purpose and inclusion rule (purpose.md)
- src/curate.py runs the rule on the Lab 4 archive: 47 of 84 images kept, 4 series, 3 patients
- Manifest (outputs/manifest.csv) and curation log for the 13 defects (curation_log.md)
- Air check on every CT series. S8 was missing its RescaleIntercept, so we put it back
- Orthanc running locally, nothing uploaded yet

## Who does what

- Αλέξανδρος (A): curation, R2
- Βλάσης (B): de-identification and shape attack, R1
- Πελοπίδας (C): Orthanc upload, QIDO, FHIR, clinical file, R3
- R4 together

## What we'll measure

- What we keep and drop
- Air before and after the fix, and on what Orthanc sends back
- Leak scan
- Shape attack (the brief says 7 of 10 studies match), before and after one change

## Risks

- 3 patients is too few to answer the question
- If the study needs 3D instead of 2D, we're down to one patient
- Lab 5 isn't done yet, and the de-identification builds on it
