"""Work package 1: curation.

Opens every file in the Lab 4 archive, applies the inclusion rule in
purpose.md, measures air on every CT slice and writes three tables:

    outputs/manifest.csv    one row per file, with the decision and the reason
    outputs/series.csv      one row per series
    outputs/air_check.csv   air in HU for every CT series, before and after repair

Nothing in the archive is changed. Repairs are written down here and applied
when the de-identified copy is made (work package 2).

Run from the project folder:
    python src/curate.py
    python src/curate.py path/to/archive path/to/patients.csv
"""

import csv
import os
import sys
from datetime import date

import numpy as np
import pydicom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COURSE = os.path.join(ROOT, "..", "hy489")
ARCHIVE = os.path.join(COURSE, "labs", "lab04", "data", "archive")
COHORT = os.path.join(COURSE, "labs", "lab01", "data", "patients.csv")
if len(sys.argv) > 1:
    ARCHIVE = sys.argv[1]
if len(sys.argv) > 2:
    COHORT = sys.argv[2]
OUT = os.path.join(ROOT, "outputs")

AIR = -1000.0
AIR_TOLERANCE = 50.0   # HU. Air further than this from -1000 fails the check
CORNER = 8             # size of the square taken from each corner, in pixels


def get(ds, name, default=""):
    """A tag as a plain value, or default if it is missing or empty."""
    if ds is None or name not in ds:
        return default
    v = ds.get(name)
    if v is None or v == "":
        return default
    return v


def corner_air(pixels):
    """Mean of the four corner squares. On these phantoms the corners are air."""
    c = CORNER
    parts = [pixels[:c, :c], pixels[:c, -c:], pixels[-c:, :c], pixels[-c:, -c:]]
    return float(np.mean([p.mean() for p in parts]))


def age_at(birth, when):
    """Age in whole years. Both dates are DICOM style, YYYYMMDD."""
    b = date(int(birth[:4]), int(birth[4:6]), int(birth[6:8]))
    w = date(int(when[:4]), int(when[4:6]), int(when[6:8]))
    return w.year - b.year - ((w.month, w.day) < (b.month, b.day))


# ---------------------------------------------------------------------------
# 1. read every file
# ---------------------------------------------------------------------------

files = []
for folder, subfolders, names in os.walk(ARCHIVE):
    subfolders.sort()
    for name in sorted(names):
        files.append(os.path.join(folder, name))

rows = []
for path in files:
    rel = os.path.relpath(path, ARCHIVE).replace(os.sep, "/")
    r = {"file": rel, "is_dicom": "yes", "pixel_error": "", "air_raw": None}
    try:
        ds = pydicom.dcmread(path, stop_before_pixels=True)
    except pydicom.errors.InvalidDicomError:
        r["is_dicom"] = "no"
        rows.append(r)
        continue

    name = str(get(ds, "PatientName"))
    parts = name.split("^")
    image_type = get(ds, "ImageType", [])
    spacing = get(ds, "PixelSpacing", [])
    position = get(ds, "ImagePositionPatient", [])

    r.update({
        "patient_id": str(get(ds, "PatientID")),
        "family": parts[0] if len(parts) > 0 else "",
        "given": parts[1] if len(parts) > 1 else "",
        "name": name,
        "birth": str(get(ds, "PatientBirthDate")),
        "sex": str(get(ds, "PatientSex")),
        "study_uid": str(get(ds, "StudyInstanceUID")),
        "study_date": str(get(ds, "StudyDate")),
        "study_description": str(get(ds, "StudyDescription")),
        "series_uid": str(get(ds, "SeriesInstanceUID")),
        "series_number": str(get(ds, "SeriesNumber")),
        "series_description": str(get(ds, "SeriesDescription")),
        "modality": str(get(ds, "Modality")),
        "body_part": str(get(ds, "BodyPartExamined")),
        "image_type": "\\".join(str(x) for x in image_type),
        "sop_uid": str(get(ds, "SOPInstanceUID")),
        "instance_number": str(get(ds, "InstanceNumber")),
        "station": str(get(ds, "StationName")),
        "institution": str(get(ds, "InstitutionName")),
        "has_pixels": False,
        "pixel_spacing": "x".join(str(x) for x in spacing),
        "slice_thickness": str(get(ds, "SliceThickness")),
        "spacing_between_slices": str(get(ds, "SpacingBetweenSlices")),
        "z": float(position[2]) if len(position) == 3 else None,
        "slope": float(get(ds, "RescaleSlope", 1)),
        "intercept": float(ds.RescaleIntercept) if "RescaleIntercept" in ds else None,
    })

    # the header read above stops before the pixels, so a broken image still
    # looks fine. Read the whole file and decode the pixels, so it shows up.
    try:
        full = pydicom.dcmread(path)
        r["has_pixels"] = "PixelData" in full
        if r["has_pixels"]:
            stored = full.pixel_array.astype(float)
            if r["modality"] == "CT":
                # absent intercept counts as 0, which is what the standard says
                intercept = r["intercept"] if r["intercept"] is not None else 0.0
                r["air_raw"] = corner_air(stored * r["slope"] + intercept)
    except Exception as e:
        r["pixel_error"] = type(e).__name__ + ": " + str(e)
    rows.append(r)

dicom = [r for r in rows if r["is_dicom"] == "yes"]

# study numbers S1, S2 ... in the order the studies first show up on disk,
# so the log can say "S8" instead of a 40 digit UID
study_label = {}
for r in dicom:
    if r["study_uid"] not in study_label:
        study_label[r["study_uid"]] = "S%d" % (len(study_label) + 1)
for r in dicom:
    r["study"] = study_label[r["study_uid"]]


# ---------------------------------------------------------------------------
# 2. facts the rule needs: per study, per series, per patient
# ---------------------------------------------------------------------------

patients_in_study = {}
for r in dicom:
    patients_in_study.setdefault(r["study_uid"], set()).add(r["patient_id"])

# the patient a study belongs to is the one most of its instances name
owner = {}
for uid in patients_in_study:
    ids = [r["patient_id"] for r in dicom if r["study_uid"] == uid]
    owner[uid] = max(set(ids), key=ids.count)

sop_count = {}
for r in dicom:
    sop_count[r["sop_uid"]] = sop_count.get(r["sop_uid"], 0) + 1

names_of_patient = {}
for r in dicom:
    names_of_patient.setdefault(r["patient_id"], set()).add(r["name"])

# link to the cohort: same surname, first name, birth date and sex
cohort = []
with open(COHORT, newline="", encoding="utf-8") as fh:
    for c in csv.DictReader(fh):
        cohort.append(c)


def link(r):
    birth = r["birth"][:4] + "-" + r["birth"][4:6] + "-" + r["birth"][6:8]
    for c in cohort:
        if (c["LAST"].upper() == r["family"] and c["FIRST"].upper() == r["given"]
                and c["BIRTHDATE"] == birth and c["GENDER"] == r["sex"]):
            return "exact", c["Id"]
    for c in cohort:
        if c["BIRTHDATE"] == birth and c["LAST"].upper()[:4] == r["family"][:4]:
            return "partial", c["Id"]
    return "none", ""


link_of = {}
for r in dicom:
    if r["patient_id"] not in link_of:
        link_of[r["patient_id"]] = link(r)

# slice gaps per series, from ImagePositionPatient (original slices only; a
# file with broken pixels still has a readable position, so it counts here)
gaps = {}
for r in dicom:
    if r["z"] is not None and r["image_type"].startswith("ORIGINAL"):
        gaps.setdefault(r["series_uid"], []).append(r["z"])
for uid in gaps:
    z = sorted(set(gaps[uid]))
    gaps[uid] = sorted(set(round(b - a, 3) for a, b in zip(z, z[1:])))


# ---------------------------------------------------------------------------
# 3. the rule, one instance at a time. First rule that fails is the reason.
# ---------------------------------------------------------------------------

def repaired_air(r):
    """Air after the repair, and the intercept used.

    The only repair is for a missing RescaleIntercept. Every other series from
    the same scanner uses -1024. If putting -1024 back brings air to -1000 we
    use it; if not, there is no repair and the series fails.
    """
    if r["air_raw"] is None:
        return None, None
    if r["intercept"] is not None:
        return r["air_raw"], r["intercept"]
    fixed = r["air_raw"] - 1024.0
    if abs(fixed - AIR) <= AIR_TOLERANCE:
        return fixed, -1024.0
    return r["air_raw"], 0.0


def decide(r):
    """Returns (decision, reason, flags, defects)."""
    flags = []
    defects = []

    if r["is_dicom"] == "no":
        return "exclude", "not a DICOM file (the migration notes)", "", "10"

    if r["modality"] != "CT":
        what = {"CR": "a chest X-ray", "MR": "an MR", "US": "an ultrasound",
                "SC": "a screen capture", "SR": "a written report"}.get(r["modality"], r["modality"])
        reason = "not CT, it is " + what
        d = []
        if r["modality"] == "CR":
            d.append("3")
        if r["modality"] == "MR":
            d.append("6")
        if r["modality"] == "SC":
            d.append("8")
            reason += " with the patient's name burned into the pixels"
        return "exclude", reason, "", ",".join(d)

    if "LOCALIZER" in r["image_type"]:
        return "exclude", "scout image, used to plan the scan, not an axial slice", "", ""

    if not r["image_type"].startswith("ORIGINAL"):
        reason = "derived copy (" + r["image_type"] + "), not what the scanner made"
        d = ""
        if sop_count[r["sop_uid"]] > 1:
            reason += "; it reuses the SOPInstanceUID of another slice in the series"
            d = "2"
        return "exclude", reason, "", d

    if r["body_part"] != "CHEST":
        reason = "not chest, body part is " + (r["body_part"] or "blank")
        d = ""
        if len(patients_in_study[r["study_uid"]]) > 1:
            reason += "; the study also mixes two patients"
            d = "1"
        return "exclude", reason, "", d

    if len(patients_in_study[r["study_uid"]]) > 1:
        return "exclude", "study holds more than one patient", "", "1"

    status, cohort_id = link_of[r["patient_id"]]
    if status != "exact":
        reason = "patient not found in the cohort, so no clinical data can be attached"
        if r["institution"] and "PAGNI" not in r["institution"]:
            reason += "; scanned at " + r["institution"]
        return "exclude", reason, "", "11"

    if r["pixel_error"]:
        return "exclude", "pixels do not decode, the file is cut short", "", "9"

    if not r["pixel_spacing"]:
        return "exclude", "no PixelSpacing, sizes cannot be given in mm", "", "6"

    air, intercept = repaired_air(r)
    if air is None or abs(air - AIR) > AIR_TOLERANCE:
        return "exclude", "air does not read about -1000 HU", "", "4"
    if r["intercept"] is None:
        flags.append("repair: RescaleIntercept missing, set to -1024")
        defects.append("4")

    if age_at(r["birth"], r["study_date"]) < 18:
        return "exclude", "patient under 18 at the scan", "", ""

    # kept, but with something to note
    series_gaps = gaps.get(r["series_uid"], [])
    if len(series_gaps) > 1:
        flags.append("uneven slice gaps " + "/".join(str(g) for g in series_gaps) + " mm, a slice is missing")
        defects.append("5")
    if r["slice_thickness"] and r["spacing_between_slices"] and \
            float(r["slice_thickness"]) != float(r["spacing_between_slices"]):
        flags.append("SliceThickness %s but SpacingBetweenSlices %s" % (r["slice_thickness"], r["spacing_between_slices"]))
        if "5" not in defects:
            defects.append("5")
    broken = [x for x in dicom if x["series_uid"] == r["series_uid"] and x["pixel_error"]]
    if broken:
        flags.append("series is missing a slice, %s does not decode" % broken[0]["file"])
        defects.append("9")
    dups = [x for x in dicom if x["sop_uid"] == r["sop_uid"] and x is not r]
    if dups:
        flags.append("a derived copy with the same SOPInstanceUID was dropped (%s)" % dups[0]["file"])
        defects.append("2")
    if len(names_of_patient[r["patient_id"]]) > 1:
        flags.append("same PatientID has %d name spellings" % len(names_of_patient[r["patient_id"]]))
        defects.append("13")

    return "include", "meets every part of the rule", "; ".join(flags), ",".join(defects)


for r in rows:
    r["decision"], r["reason"], r["flags"], r["defects"] = decide(r)
    # defect 12: header and cohort disagree on sex or surname spelling
    if r["is_dicom"] == "yes" and link_of[r["patient_id"]][0] == "partial":
        r["defects"] = (r["defects"] + ",12").strip(",")


# ---------------------------------------------------------------------------
# 4. write the tables
# ---------------------------------------------------------------------------

os.makedirs(OUT, exist_ok=True)

manifest_cols = ["file", "study", "series_number", "instance_number", "modality",
                 "body_part", "image_type", "patient_id", "study_date",
                 "study_description", "series_description",
                 "decision", "reason", "flags", "defects",
                 "study_uid", "series_uid", "sop_uid"]
with open(os.path.join(OUT, "manifest.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(manifest_cols)
    for r in rows:
        w.writerow([r.get(c, "") for c in manifest_cols])

series = {}
for r in dicom:
    series.setdefault(r["series_uid"], []).append(r)

with open(os.path.join(OUT, "series.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["study", "series_number", "modality", "body_part", "study_date",
                "study_description", "series_description", "patient_id",
                "cohort_link", "age_at_scan", "instances", "included", "excluded",
                "decision"])
    for uid, rs in sorted(series.items(), key=lambda kv: (int(kv[1][0]["study"][1:]), kv[1][0]["series_number"])):
        n_in = sum(1 for r in rs if r["decision"] == "include")
        n_out = len(rs) - n_in
        decision = "include" if n_in and not n_out else ("include, part" if n_in else "exclude")
        pid = owner[rs[0]["study_uid"]]
        w.writerow([rs[0]["study"], rs[0]["series_number"], rs[0]["modality"],
                    rs[0]["body_part"], rs[0]["study_date"], rs[0]["study_description"],
                    rs[0]["series_description"], pid, link_of[pid][0],
                    age_at(rs[0]["birth"], rs[0]["study_date"]),
                    len(rs), n_in, n_out, decision])

with open(os.path.join(OUT, "air_check.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["study", "series_number", "series_description", "slices_measured",
                "intercept_in_file", "air_as_stored_hu", "intercept_used",
                "air_after_repair_hu", "result"])
    for uid, rs in sorted(series.items(), key=lambda kv: int(kv[1][0]["study"][1:])):
        ct = [r for r in rs if r["modality"] == "CT" and r["air_raw"] is not None
              and "LOCALIZER" not in r["image_type"] and r["image_type"].startswith("ORIGINAL")]
        if not ct:
            continue
        raw = np.mean([r["air_raw"] for r in ct])
        fixed = [repaired_air(r) for r in ct]
        after = np.mean([f[0] for f in fixed])
        in_file = ct[0]["intercept"]
        result = "pass" if abs(after - AIR) <= AIR_TOLERANCE else "fail"
        if in_file is None and result == "pass":
            result = "pass after repair"
        w.writerow([rs[0]["study"], rs[0]["series_number"], rs[0]["series_description"],
                    len(ct), "missing" if in_file is None else "%g" % in_file,
                    "%.1f" % raw, "%g" % fixed[0][1], "%.1f" % after, result])


# ---------------------------------------------------------------------------
# 5. a short summary on screen
# ---------------------------------------------------------------------------

inc = [r for r in rows if r["decision"] == "include"]
print("files on disk:        %d" % len(rows))
print("DICOM instances:      %d" % len(dicom))
print("patients / studies / series: %d / %d / %d" % (
    len(set(r["patient_id"] for r in dicom)), len(patients_in_study), len(series)))
print("included instances:   %d" % len(inc))
print("included series:      %d" % len(set(r["series_uid"] for r in inc)))
print("included studies:     %d" % len(set(r["study_uid"] for r in inc)))
print("included patients:    %d" % len(set(r["patient_id"] for r in inc)))
print()
reasons = {}
for r in rows:
    if r["decision"] == "exclude":
        reasons[r["reason"]] = reasons.get(r["reason"], 0) + 1
print("excluded, by reason:")
for k, v in sorted(reasons.items(), key=lambda kv: -kv[1]):
    print("  %3d  %s" % (v, k))
print()
print("wrote outputs/manifest.csv, outputs/series.csv, outputs/air_check.csv")
