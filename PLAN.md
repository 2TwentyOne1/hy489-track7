# Project plan - Track 7: An imaging research collection

Team: Αλέξανδρος Κυριακίδης, Βλάσης Παπαδόπουλος, Πελοπίδας Ντόλας

## Question

What does a lung texture study on adult chest CT need from the images, and how much re-identification risk comes with keeping it?

The study compares lung texture on chest CT between smokers and non-smokers. It needs chest CT with correct HU values. For each patient it also needs age, sex and smoking status.

## Done so far

- We wrote the study purpose and the inclusion rule.
- We wrote a script that runs the rule on the Lab 4 archive. It keeps 47 of the 84 images, which is 4 chest CT series from 3 patients.
- We made a manifest of every file, with the reason it was kept or dropped.
- We wrote a curation log with a decision for each of the 13 defects.
- We checked air on every CT series. S8 was missing its RescaleIntercept, so we put it back.
- Orthanc runs locally. Nothing is uploaded yet.

## Who does what

- Αλέξανδρος Κυριακίδης (A): does the curation and writes R2.
- Βλάσης Παπαδόπουλος (B): does the de-identification and the shape attack, and writes R1.
- Πελοπίδας Ντόλας (C): uploads to Orthanc, checks it with QIDO, builds the FHIR index and the clinical file, and writes R3.
- We write R4 together.

## What we'll measure

- How much of the archive we keep and what we drop.
- Air before and after the fix, and again on what Orthanc sends back.
- A leak scan, to check nothing identifying is left.
- The shape attack. The brief says it matches 7 of 10 studies. We'll run it on our collection, then try one change to lower that.

## Risks

- 3 patients is too few to answer the question, but it's enough to test the pipeline.
- We chose 2D. If the study needs 3D, we're left with one patient.
- None of us has done Lab 5 yet, and the de-identification builds on it. It's due 4 Dec.
