# HY-489 Track 7 · An imaging research collection

Chest CT collection for a lung texture study, built from the Lab 4 archive.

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

The repo is private, so ask Alexander to add you as a collaborator first.

The scripts find the data by relative path (`../hy489/labs/lab04/data/archive` and `../hy489/labs/lab01/data/patients.csv`). If yours is somewhere else, pass the paths as arguments.

## Setup

```bash
python3 -m venv ../hy489/labs/lab01/.venv      # skip if you already have it from Lab 1
source ../hy489/labs/lab01/.venv/bin/activate
pip install "pydicom>=3.0" numpy pandas matplotlib requests
```

## Reproduce what's done so far

```bash
python src/curate.py
```

This takes a few seconds and writes `outputs/manifest.csv`, `outputs/series.csv` and `outputs/air_check.csv`. It prints:

```
files on disk:        85
DICOM instances:      84
patients / studies / series: 9 / 10 / 12
included instances:   47
included series:      4
included studies:     4
included patients:    3
```

## The server

```bash
cd serve
docker compose up -d
```

Web UI at http://localhost:8042 (orthanc / orthanc), DICOMweb at http://localhost:8042/dicom-web. Only de-identified files get uploaded, never the originals.

## Files

| File | What |
|---|---|
| `purpose.md` | the study purpose and the inclusion rule |
| `curation_log.md` | a decision for each of the 13 defects, and the air check |
| `PLAN.md` | the one-page plan |
| `CONTRIBUTIONS.md` | who did what, and the tools used |
| `src/curate.py` | inventory + rule + air check |
| `outputs/` | every table in the report |
| `serve/` | Orthanc compose file |
