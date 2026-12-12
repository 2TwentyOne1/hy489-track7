"""R2: the Article 78 quality and utility label, computed.

Uses the five dimensions and the grading of lectures/week11/catalogue.py
(completeness, correctness, concordance, plausibility, currency; A at 95,
B at 85, C at 70, D at 50, E below; each dimension scores as its worst check),
with the checks rewritten for a CT collection and its clinical file.

Runs on the hospital's side: currency needs the key to find each patient's
smoking records.

    outputs/quality_checks.csv     every check: passed, checked, percent, grade
    outputs/quality_label.csv      per dimension: worst check, grade, mean
    outputs/quality_by_series.csv  per series: slices, expected, gaps, geometry, air, lung
    outputs/quality_currency.csv   per study: how old the smoking record is

Run from the project folder, after clinical.py:
    python src/quality_label.py
"""

import csv
import os
from collections import Counter, defaultdict
from datetime import date

import numpy as np
import pydicom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COURSE = os.path.join(ROOT, "..", "hy489")
ARCHIVE = os.path.join(COURSE, "labs", "lab04", "data", "archive")
OBS = os.path.join(COURSE, "labs", "lab01", "data", "observations.csv")
OUT = os.path.join(ROOT, "outputs")
KEY = os.path.join(ROOT, "key")
RELEASE = os.path.join(ROOT, "release")

GRADES = [(95.0, "A"), (85.0, "B"), (70.0, "C"), (50.0, "D"), (0.0, "E")]   # from catalogue.py
SMOKING_ANSWERS = {"Never smoker", "Former smoker", "Current every day smoker", "Current some day smoker"}


def grade(score):
    for threshold, letter in GRADES:
        if score >= threshold:
            return letter
    return "E"


def days(a, b):
    a, b = str(a), str(b)
    return (date(int(b[:4]), int(b[4:6]), int(b[6:8])) - date(int(a[:4]), int(a[4:6]), int(a[6:8]))).days


checks = []


def check(dimension, label, passed, checked):
    pct = 100.0 * passed / checked if checked else 100.0
    checks.append({"dimension": dimension, "check": label, "passed": passed, "checked": checked,
                   "percent": round(pct, 2), "grade": grade(pct)})


# ---------------------------------------------------------------------------
# read the release, grouped by series, and the clinical file
# ---------------------------------------------------------------------------

series = defaultdict(list)
for folder, subs, names in os.walk(RELEASE):
    for n in names:
        ds = pydicom.dcmread(os.path.join(folder, n))
        series[(str(ds.PatientID), str(ds.StudyInstanceUID), str(ds.SeriesInstanceUID))].append(ds)
for k in series:
    series[k].sort(key=lambda d: float(d.ImagePositionPatient[2]))
instances = [d for v in series.values() for d in v]
clinical = {r["study_uid"]: r for r in csv.DictReader(open(os.path.join(OUT, "clinical.csv"), encoding="utf-8"))}

REQUIRED = ["RescaleSlope", "RescaleIntercept", "RescaleType", "PixelSpacing", "SliceThickness",
            "ImagePositionPatient", "ImageOrientationPatient", "PatientSex", "PatientAge"]

# per series: how many slices the position grid says there should be
by_series = []
gaps_ok = gaps_all = 0
for n, ((pid, st, se), ds_list) in enumerate(sorted(series.items()), 1):
    z = [float(d.ImagePositionPatient[2]) for d in ds_list]
    steps = [round(b - a, 3) for a, b in zip(z, z[1:])]
    step = Counter(steps).most_common(1)[0][0]
    expected = int(round((z[-1] - z[0]) / step)) + 1
    spacing = float(ds_list[0].SpacingBetweenSlices)
    gaps_ok += sum(1 for s in steps if abs(s - spacing) < 0.01)
    gaps_all += len(steps)
    air, lung = [], []
    for d in ds_list:
        hu = d.pixel_array * float(d.RescaleSlope) + float(d.RescaleIntercept)
        c = 8
        air.append(np.mean([hu[:c, :c].mean(), hu[:c, -c:].mean(), hu[-c:, :c].mean(), hu[-c:, -c:].mean()]))
        lung.append(hu[(hu > -950) & (hu < -400)].mean())
    by_series.append({"series": n, "pseudonym": pid, "slices": len(ds_list), "expected": expected,
                      "completeness_pct": round(100.0 * len(ds_list) / expected, 1),
                      "gaps": " ".join(str(s) for s in sorted(set(steps))),
                      "slice_thickness": " ".join(sorted({str(d.SliceThickness) for d in ds_list})),
                      "rows_x_columns": "%dx%d" % (ds_list[0].Rows, ds_list[0].Columns),
                      "pixel_spacing_mm": str(float(ds_list[0].PixelSpacing[0])),
                      "kvp": str(ds_list[0].KVP), "manufacturer": str(ds_list[0].Manufacturer),
                      "spacing_between_slices": spacing,
                      "air_hu": round(float(np.mean(air)), 1), "lung_mean_hu": round(float(np.mean(lung)), 1)})


# ---------------------------------------------------------------------------
# 1. completeness: is the value there at all
# ---------------------------------------------------------------------------

check("completeness", "slices present against the position grid",
      sum(r["slices"] for r in by_series), sum(r["expected"] for r in by_series))
present = sum(1 for d in instances for k in REQUIRED if d.get(k) not in (None, ""))
check("completeness", "attributes the study needs, present in every instance", present, len(instances) * len(REQUIRED))
check("completeness", "studies with age, sex and a known smoking status",
      sum(1 for r in clinical.values() if r["age_at_scan"] and r["sex"] and r["smoking_status"] != "unknown"),
      len(clinical))

# ---------------------------------------------------------------------------
# 2. correctness: is the value a legal value
# ---------------------------------------------------------------------------

check("correctness", "UIDs under 2.25, digits and dots, at most 64 characters",
      sum(1 for d in instances for k in ("StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID", "FrameOfReferenceUID")
          if str(d.get(k)).startswith("2.25.") and len(str(d.get(k))) <= 64
          and str(d.get(k)).replace(".", "").isdigit()),
      len(instances) * 4)
check("correctness", "CT, CHEST, ORIGINAL in every instance",
      sum(1 for d in instances if d.Modality == "CT" and d.BodyPartExamined == "CHEST" and d.ImageType[0] == "ORIGINAL"),
      len(instances))
check("correctness", "RescaleType is HU and PixelSpacing is positive",
      sum(1 for d in instances if d.RescaleType == "HU" and all(float(x) > 0 for x in d.PixelSpacing)), len(instances))
check("correctness", "clinical sex is M or F, smoking status is a LOINC 72166-2 answer",
      sum(1 for r in clinical.values() if r["sex"] in ("M", "F") and r["smoking_status"] in SMOKING_ANSWERS),
      len(clinical))

# ---------------------------------------------------------------------------
# 3. concordance: do two records of the same fact agree
# ---------------------------------------------------------------------------

check("concordance", "SliceThickness equals SpacingBetweenSlices",
      sum(1 for d in instances if abs(float(d.SliceThickness) - float(d.SpacingBetweenSlices)) < 0.01), len(instances))
check("concordance", "gaps between slice positions equal SpacingBetweenSlices", gaps_ok, gaps_all)
check("concordance", "SliceLocation equals the z of ImagePositionPatient",
      sum(1 for d in instances if abs(float(d.SliceLocation) - float(d.ImagePositionPatient[2])) < 0.01), len(instances))
check("concordance", "sex and age in the images agree with the clinical file",
      sum(1 for d in instances if clinical[str(d.StudyInstanceUID)]["sex"] == str(d.PatientSex)
          and int(clinical[str(d.StudyInstanceUID)]["age_at_scan"]) == int(str(d.PatientAge)[:3])),
      len(instances))

# ---------------------------------------------------------------------------
# 4. plausibility: could the value be true
# ---------------------------------------------------------------------------

air_ok = lung_ok = 0
for d in instances:
    hu = d.pixel_array * float(d.RescaleSlope) + float(d.RescaleIntercept)
    c = 8
    a = np.mean([hu[:c, :c].mean(), hu[:c, -c:].mean(), hu[-c:, :c].mean(), hu[-c:, -c:].mean()])
    air_ok += abs(a + 1000) <= 50
    lung_ok += -950 <= hu[(hu > -950) & (hu < -400)].mean() <= -600
check("plausibility", "air within 50 HU of -1000 on every slice", air_ok, len(instances))
check("plausibility", "mean lung HU between -950 and -600 on every slice", lung_ok, len(instances))
check("plausibility", "pixel spacing between 0.3 and 1.5 mm",
      sum(1 for d in instances if all(0.3 <= float(x) <= 1.5 for x in d.PixelSpacing)), len(instances))
check("plausibility", "age at scan between 18 and 100",
      sum(1 for r in clinical.values() if 18 <= int(r["age_at_scan"]) <= 100), len(clinical))

# ---------------------------------------------------------------------------
# 5. currency: how old is the smoking status the clinical file reports
# ---------------------------------------------------------------------------

cohort_of = {r["pseudonym"]: r["cohort_id"] for r in csv.DictReader(open(os.path.join(KEY, "cohort_link.csv"), encoding="utf-8"))}
scan_of = {}
for r in csv.DictReader(open(os.path.join(KEY, "crosswalk.csv"), encoding="utf-8")):
    new = str(pydicom.dcmread(os.path.join(RELEASE, r["output"]), stop_before_pixels=True).StudyInstanceUID)
    if new not in scan_of:
        scan_of[new] = (r["pseudonym"], str(pydicom.dcmread(os.path.join(ARCHIVE, r["source"]),
                                                            stop_before_pixels=True).StudyDate))
smoke = defaultdict(list)
for r in csv.DictReader(open(OBS, encoding="utf-8")):
    if r["CODE"] == "72166-2":
        smoke[r["PATIENT"]].append(r["DATE"][:10].replace("-", ""))
age_days, currency_rows = [], []
for uid, (pseudo, scan) in sorted(scan_of.items(), key=lambda x: x[1]):
    before = [d for d in smoke[cohort_of[pseudo]] if d <= scan]
    a = days(max(before), scan) if before else None
    age_days.append(a)
    currency_rows.append({"pseudonym": pseudo, "study_uid": uid, "days_since_smoking_record": a,
                          "years": round(a / 365.25, 1) if a is not None else ""})
for years in (1, 2, 5):
    check("currency", "smoking status recorded within %d year%s before the scan" % (years, "s" if years > 1 else ""),
          sum(1 for a in age_days if a is not None and a <= 365 * years), len(age_days))


# ---------------------------------------------------------------------------
# the label
# ---------------------------------------------------------------------------

label = []
for dim in ("completeness", "correctness", "concordance", "plausibility", "currency"):
    rows = [c for c in checks if c["dimension"] == dim]
    worst = min(rows, key=lambda c: c["percent"])
    mean = sum(c["percent"] for c in rows) / len(rows)
    label.append({"dimension": dim, "worst_check": worst["check"], "worst_pct": worst["percent"],
                  "grade": grade(worst["percent"]), "mean_pct": round(mean, 2), "mean_grade": grade(mean)})
overall = min(label, key=lambda r: r["worst_pct"])
mean_all = sum(r["mean_pct"] for r in label) / len(label)
label.append({"dimension": "LABEL", "worst_check": "worst dimension: " + overall["dimension"],
              "worst_pct": overall["worst_pct"], "grade": overall["grade"],
              "mean_pct": round(mean_all, 2), "mean_grade": grade(mean_all)})


def write(name, rows, fields):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


write("quality_checks.csv", checks, ["dimension", "check", "passed", "checked", "percent", "grade"])
write("quality_label.csv", label, ["dimension", "worst_check", "worst_pct", "grade", "mean_pct", "mean_grade"])
write("quality_by_series.csv", by_series, list(by_series[0].keys()))
write("quality_currency.csv", currency_rows, ["pseudonym", "study_uid", "days_since_smoking_record", "years"])

for c in checks:
    print("%-13s %-60s %3d/%-4d %6.2f%%  %s" % (c["dimension"], c["check"][:60], c["passed"], c["checked"],
                                               c["percent"], c["grade"]))
print()
for r in label:
    print("%-13s worst %6.2f%% grade %s   mean %6.2f%% grade %s" % (r["dimension"], r["worst_pct"], r["grade"],
                                                                 r["mean_pct"], r["mean_grade"]))
print("smoking status age in days, per study:", sorted(a for a in age_days if a is not None))
