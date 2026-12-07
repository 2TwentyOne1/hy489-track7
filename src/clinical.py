"""Work package 3: the clinical variables, joined through the pseudonym.

This is the hospital's side: it needs key/, so only the key holder runs it.
For each released study it finds the patient in the Lab 1 cohort (same
surname, first name, birth date and sex, the rule curate.py used), works out
age on the scan day and the last smoking status recorded on or before the
scan, and writes them next to the pseudonym. Nothing else leaves: no cohort
ID, no dates, no names.

    outputs/clinical.csv     pseudonym, study_uid, age_at_scan, sex, smoking_status, group
    key/cohort_link.csv      pseudonym, PatientID, cohort Id. Key material

Run from the project folder, after deidentify.py:
    python src/clinical.py
"""

import csv
import os
import sys
from datetime import date

import pydicom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COURSE = os.path.join(ROOT, "..", "hy489")
ARCHIVE = os.path.join(COURSE, "labs", "lab04", "data", "archive")
COHORT = os.path.join(COURSE, "labs", "lab01", "data", "patients.csv")
OBS = os.path.join(COURSE, "labs", "lab01", "data", "observations.csv")
OUT = os.path.join(ROOT, "outputs")
KEY = os.path.join(ROOT, "key")
RELEASE = os.path.join(ROOT, "release")

SMOKING = "72166-2"     # LOINC, Tobacco smoking status
GROUP = {"Current every day smoker": "smoker", "Current some day smoker": "smoker",
         "Former smoker": "former", "Never smoker": "never"}
FIELDS = ["pseudonym", "study_uid", "age_at_scan", "sex", "smoking_status", "group"]


def age_at(birth, when):
    b = date(int(birth[:4]), int(birth[4:6]), int(birth[6:8]))
    w = date(int(when[:4]), int(when[4:6]), int(when[6:8]))
    return w.year - b.year - ((w.month, w.day) < (b.month, b.day))


cohort = list(csv.DictReader(open(COHORT, encoding="utf-8")))
smoking = {}
for r in csv.DictReader(open(OBS, encoding="utf-8")):
    if r["CODE"] == SMOKING:
        smoking.setdefault(r["PATIENT"], []).append((r["DATE"][:10].replace("-", ""), r["VALUE"]))

# the key: which source file became which released file, and the new study UID
crosswalk = list(csv.DictReader(open(os.path.join(KEY, "crosswalk.csv"), encoding="utf-8")))
study_of = {}
for c in crosswalk:
    ds = pydicom.dcmread(os.path.join(RELEASE, c["output"]), stop_before_pixels=True)
    study_of[c["source"]] = str(ds.StudyInstanceUID)

rows, links, seen = [], {}, set()
for c in crosswalk:
    new_study = study_of[c["source"]]
    if new_study in seen:
        continue
    seen.add(new_study)
    ds = pydicom.dcmread(os.path.join(ARCHIVE, c["source"]), stop_before_pixels=True)
    parts = str(ds.PatientName).upper().split("^")
    family, given = parts[0], parts[1] if len(parts) > 1 else ""
    birth = str(ds.PatientBirthDate)
    scan = str(ds.StudyDate)

    match = [p for p in cohort if p["LAST"].upper() == family and p["FIRST"].upper() == given
             and p["BIRTHDATE"] == "%s-%s-%s" % (birth[:4], birth[4:6], birth[6:8])
             and p["GENDER"] == str(ds.PatientSex)]
    if len(match) != 1:
        sys.exit("no single cohort match for %s, stopping" % c["pseudonym"])
    cohort_id = match[0]["Id"]
    links[c["pseudonym"]] = {"pseudonym": c["pseudonym"], "patient_id": str(ds.PatientID), "cohort_id": cohort_id}

    before = sorted(x for x in smoking.get(cohort_id, []) if x[0] <= scan)
    status = before[-1][1] if before else "unknown"
    rows.append({"pseudonym": c["pseudonym"], "study_uid": new_study, "age_at_scan": age_at(birth, scan),
                 "sex": str(ds.PatientSex), "smoking_status": status, "group": GROUP.get(status, "unknown")})

with open(os.path.join(OUT, "clinical.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS)
    w.writeheader()
    w.writerows(rows)
with open(os.path.join(KEY, "cohort_link.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["pseudonym", "patient_id", "cohort_id"])
    w.writeheader()
    w.writerows(links.values())

# quick check: nothing from the key or the cohort in the clinical file
text = open(os.path.join(OUT, "clinical.csv"), encoding="utf-8").read()
leaked = [v for l in links.values() for v in (l["patient_id"], l["cohort_id"]) if v in text]
print("studies: %d, patients: %d, leaked IDs: %d" % (len(rows), len(links), len(leaked)))
for r in rows:
    print("%s  age %s  %s  %s" % (r["pseudonym"], r["age_at_scan"], r["sex"], r["smoking_status"]))
