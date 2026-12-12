"""Work package 2: the leak scan, and checks on the release.

Collects every identifying value in the ORIGINAL archive (all 84 files, not
only the ones we kept) and looks for each one in every attribute of every
released file, file meta and sequences included. Also checks private tags,
the profile allow-list, the UIDs, the date shift, the counts against the
manifest, and air on the released pixels.

    outputs/leak_scan.csv          one row per check, pass or fail
    outputs/leak_hits.csv          every hit, if there are any
    outputs/air_check_release.csv  air in HU per released series

Run from the project folder, after deidentify.py:
    python src/leak_scan.py
"""

import csv
import os
import sys
from collections import defaultdict
from datetime import date

import numpy as np
import pydicom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVE = os.path.join(ROOT, "..", "hy489", "labs", "lab04", "data", "archive")
if len(sys.argv) > 1:
    ARCHIVE = sys.argv[1]
OUT = os.path.join(ROOT, "outputs")
RELEASE = os.path.join(ROOT, "release")

# values of these must not appear anywhere in the release
NAMES = ["PatientName", "ReferringPhysicianName", "OperatorsName", "PerformingPhysicianName"]
IDS = ["PatientID", "OtherPatientIDs", "AccessionNumber", "StudyID", "InstitutionName",
       "InstitutionAddress", "StationName", "DeviceSerialNumber"]
DATES = ["PatientBirthDate", "StudyDate", "SeriesDate", "AcquisitionDate", "ContentDate",
         "StudyTime", "SeriesTime", "AcquisitionTime", "ContentTime"]
UIDS = ["StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID", "FrameOfReferenceUID"]
MIN_NEEDLE = 4   # shorter values (StudyID "S1") would match by chance everywhere


def files_under(root):
    out = []
    for folder, subs, names in os.walk(root):
        subs.sort()
        for n in sorted(names):
            out.append(os.path.join(folder, n))
    return out


def all_values(ds, prefix=""):
    """(label, VR, text) for every element, sequences and file meta included."""
    out = []
    for elem in ds:
        label = prefix + (elem.keyword or str(elem.tag))
        if elem.VR == "SQ":
            for i, item in enumerate(elem.value):
                out += all_values(item, "%s[%d]." % (label, i))
        elif elem.tag != 0x7FE00010:
            v = elem.value
            if isinstance(v, bytes):
                v = v.decode("latin-1", "ignore")
            out.append((label, elem.VR, str(v)))
    return out


def days_between(a, b):
    return (date(int(b[:4]), int(b[4:6]), int(b[6:8])) - date(int(a[:4]), int(a[4:6]), int(a[6:8]))).days


checks = []


def check(name, ok, detail=""):
    checks.append({"check": name, "result": "pass" if ok else "FAIL", "detail": detail})


# ---------------------------------------------------------------------------
# 1. the needles, from the original archive
# ---------------------------------------------------------------------------

text_needles, date_needles, uid_needles = set(), set(), set()
for path in files_under(ARCHIVE):
    try:
        ds = pydicom.dcmread(path, stop_before_pixels=True)
    except Exception:
        continue
    for kw in NAMES + IDS:
        v = str(ds.get(kw, "") or "")
        if v:
            text_needles.add(v)
            text_needles.update(v.replace("^", " ").split())
    for kw in DATES:
        v = str(ds.get(kw, "") or "")
        if v:
            date_needles.add(v)
    for kw in UIDS:
        v = str(ds.get(kw, "") or "")
        if v:
            uid_needles.add(v)
text_needles = {n for n in text_needles if len(n) >= MIN_NEEDLE}


# ---------------------------------------------------------------------------
# 2. look for them in every released file
# ---------------------------------------------------------------------------

allowed = {r["keyword"] for r in csv.DictReader(open(os.path.join(ROOT, "profile.csv"), encoding="utf-8"))
           if r["keyword"] and r["action"] != "remove"}
manifest = [r for r in csv.DictReader(open(os.path.join(OUT, "manifest.csv"), encoding="utf-8"))
            if r["decision"] == "include"]

hits = []
private, not_allowed, meta_mismatch, bad_uid = 0, set(), 0, 0
not_removed, burned = 0, 0
released = []
for path in files_under(RELEASE):
    rel = os.path.relpath(path, RELEASE)
    ds = pydicom.dcmread(path)
    released.append(ds)
    for label, vr, text in all_values(ds.file_meta, "meta.") + all_values(ds):
        for n in text_needles | uid_needles:
            if n in text:
                hits.append({"file": rel, "attribute": label, "found": n})
        if vr != "UI":    # a long UID contains 6-8 digit runs by chance
            for n in date_needles:
                if n in text:
                    hits.append({"file": rel, "attribute": label, "found": n})
    for elem in ds:
        if elem.tag.is_private:
            private += 1
        elif elem.keyword not in allowed:
            not_allowed.add(elem.keyword or str(elem.tag))
    for kw in UIDS:
        v = str(ds.get(kw))
        if not v.startswith("2.25.") or len(v) > 64:
            bad_uid += 1
    if ds.file_meta.MediaStorageSOPInstanceUID != ds.SOPInstanceUID:
        meta_mismatch += 1
    if str(ds.get("PatientIdentityRemoved", "")) != "YES":
        not_removed += 1
    if str(ds.get("BurnedInAnnotation", "")) != "NO":
        burned += 1

# self-test: plant a surname, a study date and a station name (in a private tag)
# into an in-memory copy of one released file and check the same search finds all three
planted = pydicom.dcmread(files_under(RELEASE)[0])
name = next(n for n in sorted(text_needles) if n.isalpha() and n.isupper())
when = sorted(date_needles)[0]
station = next(n for n in sorted(text_needles) if n.startswith("CT0"))
planted.ImageComments = "seen by %s on %s" % (name, when)
planted.add_new(0x00091001, "LO", station)
found = set()
for label, vr, text in all_values(planted):
    for n in (name, when, station):
        if n in text:
            found.add(n)
check("self-test: a planted surname, date and private tag are all found", len(found) == 3,
      "%d of 3 found" % len(found))

check("identifying values from the archive found in the release", not hits,
      "%d needles (%d text, %d dates, %d UIDs), %d hits" % (len(text_needles) + len(date_needles) + len(uid_needles),
                                                   len(text_needles), len(date_needles), len(uid_needles), len(hits)))
check("private tags", private == 0, "%d found" % private)
check("attributes outside the profile", not not_allowed, ", ".join(sorted(not_allowed)) or "none")
check("UIDs under 2.25 and at most 64 characters", bad_uid == 0, "%d bad" % bad_uid)
check("file meta SOPInstanceUID matches the dataset", meta_mismatch == 0, "%d mismatches" % meta_mismatch)
check("PatientIdentityRemoved is YES", not_removed == 0, "%d files without it" % not_removed)
check("BurnedInAnnotation is NO", burned == 0, "%d files without it" % burned)


# ---------------------------------------------------------------------------
# 3. counts against the manifest
# ---------------------------------------------------------------------------

def count(rows, pid, st, se):
    return (len(rows), len({pid(r) for r in rows}), len({st(r) for r in rows}), len({se(r) for r in rows}))


want = count(manifest, lambda r: r["patient_id"], lambda r: r["study_uid"], lambda r: r["series_uid"])
got = count(released, lambda d: d.PatientID, lambda d: d.StudyInstanceUID, lambda d: d.SeriesInstanceUID)
check("instances / patients / studies / series match the manifest", want == got,
      "manifest %s, release %s" % (want, got))


# ---------------------------------------------------------------------------
# 4. dates: shifted, and the gap between one patient's studies kept
# ---------------------------------------------------------------------------

def study_dates(rows, pid, st, d):
    out = defaultdict(dict)
    for r in rows:
        out[pid(r)][st(r)] = d(r)
    return {p: sorted(v.values()) for p, v in out.items()}


before = study_dates(manifest, lambda r: r["patient_id"], lambda r: r["study_uid"], lambda r: r["study_date"])
after = study_dates(released, lambda d: d.PatientID, lambda d: d.StudyInstanceUID, lambda d: str(d.StudyDate))
gaps_before = sorted(days_between(v[0], v[-1]) for v in before.values() if len(v) > 1)
gaps_after = sorted(days_between(v[0], v[-1]) for v in after.values() if len(v) > 1)
check("gap between a patient's studies kept", gaps_before == gaps_after,
      "days before %s, after %s" % (gaps_before, gaps_after))
same = {d for v in before.values() for d in v} & {d for v in after.values() for d in v}
check("no released study date equals an original one", not same, ", ".join(sorted(same)) or "none")


# ---------------------------------------------------------------------------
# 5. air on the released pixels, per series
# ---------------------------------------------------------------------------

air = defaultdict(list)
for ds in released:
    hu = ds.pixel_array * float(ds.RescaleSlope) + float(ds.RescaleIntercept)
    c = 8
    corners = [hu[:c, :c], hu[:c, -c:], hu[-c:, :c], hu[-c:, -c:]]
    air[(str(ds.PatientID), str(ds.StudyInstanceUID), str(ds.SeriesInstanceUID))].append(
        np.mean([x.mean() for x in corners]))

air_rows = []
n = 0
for (pid, st, se), values in sorted(air.items()):
    n += 1
    mean = float(np.mean(values))
    air_rows.append({"series": n, "pseudonym": pid, "slices": len(values),
                     "air_hu": round(mean, 1), "result": "pass" if abs(mean + 1000) <= 50 else "FAIL"})
check("air within 50 HU of -1000 on every released series",
      all(r["result"] == "pass" for r in air_rows),
      ", ".join(str(r["air_hu"]) for r in air_rows))


# ---------------------------------------------------------------------------
# write it out
# ---------------------------------------------------------------------------

def write(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


write(os.path.join(OUT, "leak_scan.csv"), checks, ["check", "result", "detail"])
write(os.path.join(OUT, "leak_hits.csv"), hits, ["file", "attribute", "found"])
write(os.path.join(OUT, "air_check_release.csv"), air_rows, ["series", "pseudonym", "slices", "air_hu", "result"])

for c in checks:
    print("%-4s  %-58s %s" % (c["result"], c["check"], c["detail"]))
print("\nreleased files scanned: %d" % len(released))
