# HY-489 Track 7 · An imaging research collection

Chest CT collection for a lung texture study, built from the Lab 4 archive.

Git history: https://github.com/2TwentyOne1/hy489-track7 (private repo, ask us for access)

## Folder layout

This folder sits next to the course repository:

```
489/
├── hy489/      the course repo (git clone), holds the archive and the cohort
└── project/    this folder
```

Clone it inside your `489/` folder, next to `hy489`:

```bash
git clone git@github.com:2TwentyOne1/hy489-track7.git project
```

The repo is private, so ask Αλέξανδρος to add you first.

The scripts find the data by relative path (`../hy489/labs/lab04/data/archive` and `../hy489/labs/lab01/data/patients.csv`). If yours is somewhere else, pass the paths as arguments.

## Setup

```bash
python3 -m venv ../hy489/labs/lab01/.venv      # skip if you already have it from Lab 1
source ../hy489/labs/lab01/.venv/bin/activate
pip install "pydicom>=3.0" numpy pandas matplotlib requests "fhir.resources>=7.1"
```

## Reproduce whats done so far

Run these from the project folder, in this order. Together they take under a minute.

```bash
python src/curate.py
python src/deidentify.py
python src/leak_scan.py
python src/shape_attack.py
```

`curate.py` applies the inclusion rule and writes `outputs/manifest.csv`, `outputs/series.csv` and `outputs/air_check.csv`. It prints:

```
files on disk:        85
DICOM instances:      84
patients / studies / series: 9 / 10 / 12
included instances:   47
included series:      4
included studies:     4
included patients:    3
```

`deidentify.py` applies `profile.csv` to the 47 kept files and writes them to `release/`. It also writes `outputs/release.csv`, `outputs/deid_actions.csv` and `outputs/deid_summary.csv`. It prints:

```
instances released:   47
patients / studies / series: 3 / 4 / 4
UIDs remapped:        59
intercepts put back:  12
removed, not in profile: 0
private tags removed: 0
```

The first run makes a random secret in `key/secret.txt`. The link table, UID map and crosswalk go in `key/` too. Git ignores `key/` and `release/`. With a different secret the pseudonyms and UIDs change, but every count stays the same. Orthanc, FHIR and the clinical file have to use one release made with one secret, so whoever holds `key/` makes the release and shares only `release/`.

`leak_scan.py` writes `outputs/leak_scan.csv`, `outputs/leak_hits.csv` and `outputs/air_check_release.csv`. All 12 checks should say pass, with 0 hits. One of them is a self-test that plants three leaks and checks they are found.

`shape_attack.py` writes `outputs/attack.csv` and `outputs/attack_cost.csv`. It prints:

```
                                                      reid wrong ambig  none  pinned
Lab 5 attack: shape, against the whole archive           0     0     3     1       0
shape, attacker applies our inclusion rule first         1     0     3     0       1
shape + study date (ours are shifted)                    0     0     0     4       0
shape + sex + age, which we keep                         2     0     2     0       4
change: every series cut to 11 slices, shape             0     0     4     0       0
change: cut to 11 slices, shape + sex + age              2     0     2     0       4
change: age in 20-year bands, shape + sex + band         2     0     2     0       4
both changes: cut + sex + 20-year band                   0     0     4     0       2
```

## The server, the FHIR index and the clinical file

Start Orthanc, then run the rest from the project folder:

```bash
cd serve && docker compose up -d && cd ..
python src/upload.py
python src/check_server.py
python src/fhir_index.py
python src/clinical.py
python src/quality_label.py
```

Web UI at http://localhost:8042 (orthanc / orthanc), DICOMweb at http://localhost:8042/dicom-web. `upload.py` only sends files from `release/`, and refuses any file that isnt marked de-identified.

- `upload.py` sends the 47 files with STOW-RS, one request per study, and writes `outputs/stow.csv`. Expect sent 47, stored 47, failed 0.
- `check_server.py` uses only DICOMweb. QIDO counts every study and series against the manifest, searches every returned value for identifying data, and tries to find patients by their real ID, surname, UID and date. WADO-RS pulls all 47 back, compares the pixels and measures air again. It writes `outputs/qido_check.csv`, `outputs/qido_counts.csv` and `outputs/air_check_server.csv`. All 9 checks should pass.
- `fhir_index.py` builds one Patient per pseudonym, one ImagingStudy per study and one Endpoint from the QIDO answers. It validates them with `fhir.resources` and writes `fhir/` and `outputs/fhir_check.csv`.
- `clinical.py` needs `key/`, so only the key holder runs it. It writes `outputs/clinical.csv` with pseudonym, study, age, sex and smoking status, and nothing else.
- `quality_label.py` computes the Article 78 label (report section 8.2) with the five dimensions and grades of `lectures/week11/catalogue.py`. It also needs `key/`. It writes `outputs/quality_checks.csv`, `outputs/quality_label.csv`, `outputs/quality_by_series.csv` and `outputs/quality_currency.csv`. Expect grade E overall (currency) and C on the mean.

To start the server from empty, run `docker compose down -v` in `serve/`.

## Files

| File | What |
|---|---|
| `purpose.md` | the study purpose and the inclusion rule |
| `curation_log.md` | a decision for each of the 13 defects, and the air check |
| `PLAN.md` | the one-page plan |
| `REPORT.md` | the report, with R1 to R4 |
| `slides.pdf` | the slides for the presentation |
| `slides/` | the editable slides (`slides.pptx`), with speaker notes |
| `CONTRIBUTIONS.md` | who did what, and the tools used |
| `profile.csv` | the de-identification profile, one row per attribute |
| `src/curate.py` | inventory + rule + air check |
| `src/deidentify.py` | applies the profile, writes `release/` and `key/` |
| `src/leak_scan.py` | leak scan and checks on the release |
| `src/shape_attack.py` | the Lab 5 shape attack on the release |
| `src/upload.py` | STOW-RS upload of `release/` |
| `src/check_server.py` | QIDO and WADO-RS checks on the server |
| `src/fhir_index.py` | FHIR Patient, ImagingStudy and Endpoint, validated |
| `src/clinical.py` | the clinical file, through the pseudonym |
| `src/quality_label.py` | the Article 78 quality label |
| `fhir/` | the FHIR resources |
| `outputs/` | every table in the report |
| `serve/` | Orthanc compose file |
