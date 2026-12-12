# Contributions

Draft. We fill it in as we go, and all three of us sign it at the end.

## Who did what

| Member | Package | What they did |
|---|---|---|
| Αλέξανδρος Κυριακίδης | A, curation | purpose.md, the inclusion rule, src/curate.py, the manifest, curation log v1, Orthanc setup, PLAN.md. Started package B: profile.csv, src/deidentify.py, src/leak_scan.py, src/shape_attack.py. Started package C: src/upload.py, src/check_server.py, src/fhir_index.py, src/clinical.py, src/quality_label.py |
| Βλάσης Παπαδόπουλος | B, de-identification | |
| Πελοπίδας Ντόλας | C, serving and clinical | |

## Code we reused

| What | From | Author |
|---|---|---|
| `serve/docker-compose.yml` | course repo, `lectures/week04/docker-compose.yml`. We changed the image to `orthancteam/orthanc` so it runs on ARM | course staff |
| `src/deidentify.py`: keyed pseudonyms, UID remapping, date shift, burned-in text check | Αλέξανδρος Κυριακίδης's own Lab 5 code (`pseudonym.py`, `deident.py`, `pixels.py`) | Αλέξανδρος Κυριακίδης |
| `src/leak_scan.py`, `src/shape_attack.py`: the idea of the checks and the shape fingerprint | course repo, `labs/lab05/src/verify.py` | course staff |
| `src/quality_label.py`: the five dimensions and the grades | course repo, `lectures/week11/catalogue.py` | course staff |

## Tools

- Python 3, pydicom 3.0, numpy, pandas, requests, fhir.resources 8.4
- Orthanc (`orthancteam/orthanc` image) in Docker
- AI assistant: Claude (Anthropic) helped write `src/curate.py`, `src/deidentify.py`, `src/leak_scan.py`, `src/shape_attack.py`, `src/upload.py`, `src/check_server.py`, `src/fhir_index.py`, `src/clinical.py` and `src/quality_label.py`, and draft `purpose.md`, `curation_log.md`, `profile.csv`, `PLAN.md` the first draft of `REPORT.md` (R1 to R4 included), and the slides. Every number in them comes from running the scripts on the archive.

## Signed

- Αλέξανδρος Κυριακίδης:
- Βλάσης Παπαδόπουλος:
- Πελοπίδας Ντόλας:
