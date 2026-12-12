"""Work package 2: de-identification.

Takes the 47 instances curate.py kept, applies profile.csv to each one and
writes the release. Built from Αλέξανδρος Κυριακίδης's Lab 5 code
(pseudonym.py, deident.py, pixels.py), credited in CONTRIBUTIONS.md.

    release/                   the de-identified files. Only this goes to Orthanc
    key/                       secret, link table, UID map, crosswalk. Never in git
    outputs/release.csv        one row per released file
    outputs/deid_actions.csv   what was done to each attribute, and how often
    outputs/deid_summary.csv   the counts printed at the end

Run from the project folder, after curate.py:
    python src/deidentify.py
"""

import csv
import hashlib
import hmac
import os
import secrets
import shutil
import sys
from collections import Counter
from datetime import date, timedelta

import numpy as np
import pydicom
from pydicom.dataset import Dataset
from pydicom.uid import UID

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVE = os.path.join(ROOT, "..", "hy489", "labs", "lab04", "data", "archive")
if len(sys.argv) > 1:
    ARCHIVE = sys.argv[1]
OUT = os.path.join(ROOT, "outputs")
KEY = os.path.join(ROOT, "key")
RELEASE = os.path.join(ROOT, "release")

PREFIX = "HY489-P-"
SET_VALUES = {"StudyDescription": "CT CHEST", "SeriesDescription": "CT CHEST AXIAL"}

# the PS3.15 options we claim, with their CID 7050 codes
OPTIONS = [
    ("113100", "Basic Application Confidentiality Profile"),
    ("113101", "Clean Pixel Data Option"),
    ("113105", "Clean Descriptors Option"),
    ("113107", "Retain Longitudinal Temporal Information Modified Dates Option"),
    ("113108", "Retain Patient Characteristics Option"),
]


# ---------------------------------------------------------------------------
# keyed hashes, from Lab 5 pseudonym.py
# ---------------------------------------------------------------------------

def load_secret():
    """The key. Made once and kept in key/secret.txt, which git ignores."""
    path = os.path.join(KEY, "secret.txt")
    if not os.path.exists(path):
        os.makedirs(KEY, exist_ok=True)
        with open(path, "w") as f:
            f.write(secrets.token_hex(32))
        print("made a new secret in key/secret.txt")
    with open(path) as f:
        return f.read().strip()


def keyed(secret, *parts):
    """HMAC-SHA256 of the parts, as hex."""
    msg = "\x1f".join(str(p) for p in parts).encode()
    return hmac.new(secret.encode(), msg, hashlib.sha256).hexdigest()


def pseudonym(secret, patient_id):
    return PREFIX + keyed(secret, "patient", patient_id)[:16].upper()


def new_uid(secret, uid_map, old):
    """One old UID gives one new 2.25 UID, the same every time."""
    old = str(old)
    if old not in uid_map:
        new = UID("2.25.%d" % int(keyed(secret, "uid", old)[:32], 16))
        if new in uid_map.values():
            raise ValueError("two UIDs got the same new UID: " + old)
        uid_map[old] = new
    return uid_map[old]


def date_offset(secret, patient_id):
    """Days to move one patient's dates by. Between -365 and +365, never 0."""
    n = int(keyed(secret, "dateshift", patient_id)[:8], 16) % 730
    return n - 365 if n < 365 else n - 364


def shift(value, days):
    d = date(int(value[:4]), int(value[4:6]), int(value[6:8]))
    return (d + timedelta(days=days)).strftime("%Y%m%d")


def age_at(birth, when):
    b = date(int(birth[:4]), int(birth[4:6]), int(birth[6:8]))
    w = date(int(when[:4]), int(when[4:6]), int(when[6:8]))
    return w.year - b.year - ((w.month, w.day) < (b.month, b.day))


# ---------------------------------------------------------------------------
# burned-in text, from Lab 5 pixels.py
# ---------------------------------------------------------------------------

def find_text_band(a, saturation=0.995, min_run=4, min_pixels=8, margin=2):
    """A band of rows full of near-maximum pixels, which is what console text
    looks like. Returns (row0, row1, col0, col1) or None."""
    lo, hi = float(a.min()), float(a.max())
    if hi <= lo:
        return None
    hot = a >= lo + (hi - lo) * saturation
    per_row = hot.sum(axis=1)
    best, start = None, None
    for i, n in enumerate(list(per_row) + [0]):
        if n >= min_pixels and start is None:
            start = i
        elif n < min_pixels and start is not None:
            if best is None or i - start > best[1] - best[0]:
                best = (start, i)
            start = None
    if best is None or best[1] - best[0] < min_run:
        return None
    r0, r1 = best[0], best[1] - 1
    cols = np.nonzero(hot[r0:r1 + 1].any(axis=0))[0]
    return (max(0, r0 - margin), min(a.shape[0] - 1, r1 + margin),
            max(0, int(cols.min()) - margin), min(a.shape[1] - 1, int(cols.max()) + margin))


# ---------------------------------------------------------------------------
# read the profile, the manifest and the air check
# ---------------------------------------------------------------------------

profile = {}
for r in csv.DictReader(open(os.path.join(ROOT, "profile.csv"), encoding="utf-8")):
    if r["keyword"]:
        profile[r["keyword"]] = r["action"]

kept = [r for r in csv.DictReader(open(os.path.join(OUT, "manifest.csv"), encoding="utf-8"))
        if r["decision"] == "include"]
kept.sort(key=lambda r: (r["patient_id"], r["study_date"], r["study"],
                         int(r["series_number"]), int(r["instance_number"])))

# the intercept curation decided on, per study (defect 4: S8 has none)
intercept_for = {}
for r in csv.DictReader(open(os.path.join(OUT, "air_check.csv"), encoding="utf-8")):
    intercept_for[r["study"]] = float(r["intercept_used"])

secret = load_secret()
uid_map = {}
actions = Counter()
links = {}
release_rows = []
crosswalk = []
study_no, series_no, inst_no = {}, {}, Counter()

if os.path.exists(RELEASE):
    shutil.rmtree(RELEASE)


# ---------------------------------------------------------------------------
# one file at a time
# ---------------------------------------------------------------------------

for r in kept:
    ds = pydicom.dcmread(os.path.join(ARCHIVE, r["file"]))
    pid = str(ds.PatientID)
    pseudo = pseudonym(secret, pid)
    days = date_offset(secret, pid)
    age = age_at(str(ds.PatientBirthDate), str(ds.StudyDate))

    # 1. pixels, before anything else. Stop if a slice has text or says it has.
    band = find_text_band(ds.pixel_array)
    if band is not None or str(ds.get("BurnedInAnnotation", "")).upper() == "YES":
        sys.exit("burned-in text in %s %s, not releasing it" % (r["file"], band))

    # 2. the curation repair (defect 4)
    added_intercept = ""
    if "RescaleIntercept" not in ds:
        ds.RescaleIntercept = intercept_for[r["study"]]
        added_intercept = str(intercept_for[r["study"]])

    # 3. the header. Anything not in the profile, and every private tag, goes.
    for elem in list(ds):
        kw = elem.keyword
        if elem.tag.is_private:
            del ds[elem.tag]
            actions[("private tag", "remove")] += 1
            continue
        action = profile.get(kw)
        if action == "add":
            del ds[elem.tag]          # written fresh in step 4
            continue
        if action is None:
            del ds[elem.tag]
            actions[(kw or str(elem.tag), "remove, not in profile")] += 1
            continue
        if action == "remove":
            del ds[elem.tag]
        elif action == "empty":
            elem.value = ""
        elif action == "pseudonym":
            elem.value = pseudo
        elif action == "new uid":
            elem.value = new_uid(secret, uid_map, elem.value)
        elif action == "shift":
            elem.value = shift(str(elem.value), days)
        elif action == "set":
            elem.value = SET_VALUES[kw]
        actions[(kw, action)] += 1

    # 4. what we add
    ds.PatientAge = "%03dY" % age
    ds.BurnedInAnnotation = "NO"
    ds.PatientIdentityRemoved = "YES"
    ds.LongitudinalTemporalInformationModified = "MODIFIED"
    ds.DeidentificationMethod = "HY489 Track 7 profile.csv; " + ",".join(c for c, m in OPTIONS)
    seq = []
    for code, meaning in OPTIONS:
        item = Dataset()
        item.CodeValue = code
        item.CodingSchemeDesignator = "DCM"
        item.CodeMeaning = meaning
        seq.append(item)
    ds.DeidentificationMethodCodeSequence = seq
    for kw in ("PatientAge", "BurnedInAnnotation", "PatientIdentityRemoved",
               "LongitudinalTemporalInformationModified", "DeidentificationMethod",
               "DeidentificationMethodCodeSequence"):
        actions[(kw, "add")] += 1

    # 5. file meta has to agree with the new SOPInstanceUID
    ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID
    ds.file_meta.ImplementationVersionName = "HY489_TRACK7"

    # 6. where it goes. Folders named after the pseudonym, never the source folder
    sk = (pseudo, str(ds.StudyInstanceUID))
    rk = (pseudo, str(ds.SeriesInstanceUID))
    study_no.setdefault(sk, len([k for k in study_no if k[0] == pseudo]) + 1)
    series_no.setdefault(rk, len([k for k in series_no if k[0] == pseudo]) + 1)
    inst_no[rk] += 1
    rel = "%s/study_%02d/series_%02d/inst_%04d.dcm" % (pseudo, study_no[sk], series_no[rk], inst_no[rk])
    path = os.path.join(RELEASE, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ds.save_as(path, enforce_file_format=True)

    links[pid] = {"pseudonym": pseudo, "patient_id": pid, "date_shift_days": days}
    crosswalk.append({"source": r["file"], "output": rel, "pseudonym": pseudo})
    release_rows.append({"file": rel, "pseudonym": pseudo, "study": study_no[sk],
                         "series": series_no[rk], "instance": inst_no[rk],
                         "sex": ds.PatientSex, "age": age, "study_date": ds.StudyDate,
                         "intercept_added": added_intercept})


# ---------------------------------------------------------------------------
# write the key and the tables
# ---------------------------------------------------------------------------

def write(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


write(os.path.join(KEY, "link_table.csv"), sorted(links.values(), key=lambda x: x["pseudonym"]),
      ["pseudonym", "patient_id", "date_shift_days"])
write(os.path.join(KEY, "uid_map.csv"),
      [{"original_uid": k, "new_uid": v} for k, v in sorted(uid_map.items())],
      ["original_uid", "new_uid"])
write(os.path.join(KEY, "crosswalk.csv"), crosswalk, ["source", "output", "pseudonym"])
write(os.path.join(OUT, "release.csv"), release_rows,
      ["file", "pseudonym", "study", "series", "instance", "sex", "age", "study_date",
       "intercept_added"])
write(os.path.join(OUT, "deid_actions.csv"),
      [{"attribute": k[0], "action": k[1], "times": n} for k, n in sorted(actions.items())],
      ["attribute", "action", "times"])

summary = [
    ("instances released", len(release_rows)),
    ("patients", len(links)),
    ("studies", len(study_no)),
    ("series", len(series_no)),
    ("UIDs remapped", len(uid_map)),
    ("intercepts put back", sum(1 for x in release_rows if x["intercept_added"])),
    ("slices with burned-in text found", 0),     # the script stops if it finds any
    ("attributes removed because not in the profile", sum(n for k, n in actions.items() if k[1].startswith("remove, not"))),
    ("private tags removed", actions[("private tag", "remove")]),
]
write(os.path.join(OUT, "deid_summary.csv"), [{"what": a, "count": b} for a, b in summary], ["what", "count"])

print("instances released:   %d" % len(release_rows))
print("patients / studies / series: %d / %d / %d"
      % (len(links), len(study_no), len(series_no)))
print("UIDs remapped:        %d" % len(uid_map))
print("intercepts put back:  %d" % sum(1 for x in release_rows if x["intercept_added"]))
print("removed, not in profile: %d" % sum(n for k, n in actions.items() if k[1].startswith("remove, not")))
print("private tags removed: %d" % actions[("private tag", "remove")])
