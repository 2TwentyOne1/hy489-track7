# Contributions - Track 7

Αλέξανδρος Κυριακίδης (5435), Βλάσης Παπαδόπουλος (5482), Πελοπίδας Ντόλας (5472)

## Who did what

We split it into the 3 packages from the brief, one owner each, same as in PLAN.md. The R parts follow the brief too.
We worked together on one laptop, thats why the git history only has one author.

Αλέξανδρος Κυριακίδης (5435) - package A, curation
- purpose.md, the inclusion rule, src/curate.py, the manifest and the curation log
- the Orthanc setup in serve/
- his own Lab 5 code is the base of src/deidentify.py
- R2 (report section 8) and PLAN.md

Βλάσης Παπαδόπουλος (5482) - package B, de-identification
- profile.csv, src/deidentify.py, src/leak_scan.py, src/shape_attack.py
- R1 (report section 7)

Πελοπίδας Ντόλας (5472) - package C, serving and clinical
- src/upload.py, src/check_server.py, src/fhir_index.py, src/clinical.py
- R3 (report section 9)

All three
- R4 (report section 10), src/quality_label.py, the rest of REPORT.md and the slides

## Code we reused

- serve/docker-compose.yml -> from lectures/week04/docker-compose.yml (course staff). We changed the image to orthancteam/orthanc so it runs on ARM.
- src/deidentify.py -> the pseudonyms, UID remapping, date shift and burned in text check come from the Lab 5 code of Αλέξανδρος Κυριακίδης (pseudonym.py, deident.py, pixels.py). Lab 5 was individual so we only reused his own code.
- src/leak_scan.py and src/shape_attack.py -> the idea for the checks and the shape fingerprint comes from labs/lab05/src/verify.py (course staff).
- src/quality_label.py -> the five dimensions and the grades come from lectures/week11/catalogue.py (course staff).

## Tools

- Python 3, pydicom 3.0, numpy, pandas, requests, fhir.resources 8.4
- Orthanc (orthancteam/orthanc image) in Docker
- LibreOffice for the slides PDF
- AI assistant: Claude (Anthropic). It helped write all the scripts in src/ and draft purpose.md, curation_log.md, profile.csv, PLAN.md, REPORT.md (R1 to R4 included) and the slides. Every number in them comes from running the scripts on the archive.

## Signed

- Αλέξανδρος Κυριακίδης (5435):
- Βλάσης Παπαδόπουλος (5482):
- Πελοπίδας Ντόλας (5472):
