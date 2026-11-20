# Project plan - Track 7: An imaging research collection

Team: Αλέξανδρος Κυριακίδης, Βλάσης Παπαδόπουλος, Πελοπίδας Ντόλας

## Question

What does a lung texture study on adult chest CT need from the images, and how much re-identification risk comes with keeping it?

The study: compare lung texture on chest CT between smokers and non-smokers. It needs chest CT with correct HU, plus age, sex and smoking status.

## Done so far

- Study purpose and inclusion rule
- A script that runs the rule on the Lab 4 archive: 47 of 84 images kept, 4 series, 3 patients
- Manifest of every file with the reason it was kept or dropped
- Curation log with a decision for each of the 13 defects
- Air check on every CT series. S8 was missing its RescaleIntercept, so we put it back
- Orthanc running locally, nothing uploaded yet

## Who does what

- Αλέξανδρος Κυριακίδης (A): curation, R2
- Βλάσης Παπαδόπουλος (B): de-identification and shape attack, R1
- Πελοπίδας Ντόλας (C): Orthanc upload, QIDO, FHIR, clinical file, R3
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
