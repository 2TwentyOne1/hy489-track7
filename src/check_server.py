"""Work package 3: check what the server holds, over DICOMweb only.

QIDO-RS
  - counts per study and per series match the manifest (the key's UID map
    turns the new UIDs back into the manifest's)
  - every value QIDO returns, with includefield=all, is searched for the
    identifying values of the original archive
  - queries by the original PatientID, surname, StudyInstanceUID and study
    date all come back empty

WADO-RS (going further)
  - every instance is pulled back, its header gets the same leak search,
    its pixels are compared to the file we sent, and air is measured again
  - plus a simple radiomic feature per series: mean and spread of HU in the
    lung (pixels between -950 and -400 HU)

    outputs/qido_check.csv         one row per check, pass or fail
    outputs/qido_counts.csv        per series: manifest count and server count
    outputs/air_check_server.csv   air and lung HU per series, from served pixels

Run from the project folder, after upload.py:
    python src/check_server.py
"""

import csv
import io
import os
import sys
from collections import defaultdict

import numpy as np
import pydicom
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVE = os.path.join(ROOT, "..", "hy489", "labs", "lab04", "data", "archive")
if len(sys.argv) > 1:
    ARCHIVE = sys.argv[1]
OUT = os.path.join(ROOT, "outputs")
RELEASE = os.path.join(ROOT, "release")
BASE = "http://localhost:8042/dicom-web"
AUTH = ("orthanc", "orthanc")
JSON = {"Accept": "application/dicom+json"}

NAMES = ["PatientName", "ReferringPhysicianName", "OperatorsName", "PerformingPhysicianName"]
IDS = ["PatientID", "OtherPatientIDs", "AccessionNumber", "StudyID", "InstitutionName",
       "InstitutionAddress", "StationName", "DeviceSerialNumber"]
DATES = ["PatientBirthDate", "StudyDate", "SeriesDate", "AcquisitionDate", "ContentDate",
         "StudyTime", "SeriesTime", "AcquisitionTime", "ContentTime"]
UIDS = ["StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID", "FrameOfReferenceUID"]


def qido(path, **params):
    r = requests.get(BASE + path, params=params, headers=JSON, auth=AUTH, timeout=30)
    r.raise_for_status()
    return r.json() if r.content else []


def val(obj, tag):
    v = obj.get(tag, {}).get("Value", [""])
    return v[0] if v else ""


def json_strings(obj, label=""):
    """Every value in a DICOM JSON answer, sequences included."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out += json_strings(v, label + "/" + k if k not in ("Value", "vr") else label)
    elif isinstance(obj, list):
        for v in obj:
            out += json_strings(v, label)
    elif obj is not None:
        out.append((label, str(obj)))
    return out


def wado(study, series, sop):
    """One instance over WADO-RS, unwrapped from its multipart body."""
    url = "%s/studies/%s/series/%s/instances/%s" % (BASE, study, series, sop)
    r = requests.get(url, headers={"Accept": 'multipart/related; type="application/dicom"'}, auth=AUTH, timeout=30)
    r.raise_for_status()
    boundary = r.headers["Content-Type"].split("boundary=")[1].split(";")[0].strip('"').encode()
    part = r.content.split(b"--" + boundary)[1]
    data = part.split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n", 1)[0]
    return pydicom.dcmread(io.BytesIO(data))


checks = []


def check(name, ok, detail=""):
    checks.append({"check": name, "result": "pass" if ok else "FAIL", "detail": detail})


# ---------------------------------------------------------------------------
# what must not come back: identifying values from the original archive
# ---------------------------------------------------------------------------

text_needles, date_needles, uid_needles = set(), set(), set()
patient_ids, surnames = set(), set()
for folder, subs, names in os.walk(ARCHIVE):
    for n in names:
        try:
            ds = pydicom.dcmread(os.path.join(folder, n), stop_before_pixels=True)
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
        if ds.get("PatientID"):
            patient_ids.add(str(ds.PatientID))
        if ds.get("PatientName"):
            surnames.add(str(ds.PatientName).split("^")[0])
text_needles = {n for n in text_needles if len(n) >= 4}


def leaks(pairs):
    found = []
    for label, text in pairs:
        for n in text_needles | uid_needles:
            if n in text:
                found.append((label, n))
        if "0020000D" not in label and "0020000E" not in label and "00080018" not in label:
            for n in date_needles:
                if n in text:
                    found.append((label, n))
    return found


# ---------------------------------------------------------------------------
# 1. QIDO: walk studies, series, instances
# ---------------------------------------------------------------------------

returned = []
server = {}            # (study, series) -> list of SOP UIDs
for st in qido("/studies", includefield="all"):
    returned += json_strings(st)
    s_uid = val(st, "0020000D")
    for se in qido("/studies/%s/series" % s_uid, includefield="all"):
        returned += json_strings(se)
        se_uid = val(se, "0020000E")
        inst = qido("/studies/%s/series/%s/instances" % (s_uid, se_uid), includefield="all")
        returned += json_strings(inst)
        server[(s_uid, se_uid)] = [val(i, "00080018") for i in inst]

new_to_old = {r["new_uid"]: r["original_uid"]
              for r in csv.DictReader(open(os.path.join(ROOT, "key", "uid_map.csv"), encoding="utf-8"))}
manifest = defaultdict(int)
for r in csv.DictReader(open(os.path.join(OUT, "manifest.csv"), encoding="utf-8")):
    if r["decision"] == "include":
        manifest[(r["study"], r["study_uid"], r["series_uid"])] += 1

count_rows = []
for (study, s_old, se_old), n in sorted(manifest.items()):
    on_server = [len(v) for (s, se), v in server.items()
                 if new_to_old.get(s) == s_old and new_to_old.get(se) == se_old]
    got = on_server[0] if on_server else 0
    count_rows.append({"manifest_study": study, "manifest_instances": n, "server_instances": got,
                       "result": "pass" if n == got else "FAIL"})

check("studies on the server", len({s for s, se in server}) == len({k[1] for k in manifest}),
      "server %d, manifest %d" % (len({s for s, se in server}), len({k[1] for k in manifest})))
check("series on the server", len(server) == len(manifest), "server %d, manifest %d" % (len(server), len(manifest)))
check("instances per series match the manifest", all(r["result"] == "pass" for r in count_rows),
      ", ".join("%s %d/%d" % (r["manifest_study"], r["server_instances"], r["manifest_instances"]) for r in count_rows))
hits = leaks(returned)
check("identifying values in QIDO answers (includefield=all)", not hits,
      "%d values returned, %d hits %s" % (len(returned), len(hits), hits[:3]))

# queries an outsider might try with what they know about a patient
found = 0
for pid in patient_ids:
    found += len(qido("/studies", PatientID=pid))
for name in surnames:
    found += len(qido("/studies", PatientName=name + "*"))
originals = {(r["study_uid"], r["study_date"]) for r in csv.DictReader(open(os.path.join(OUT, "manifest.csv"), encoding="utf-8"))
             if r["decision"] == "include"}
for uid, d in originals:
    found += len(qido("/studies", StudyInstanceUID=uid))
    found += len(qido("/studies", StudyDate=d))
check("QIDO by original PatientID, surname, StudyInstanceUID or StudyDate finds nothing", found == 0,
      "%d IDs, %d surnames, %d UIDs, %d dates tried, %d results"
      % (len(patient_ids), len(surnames), len(originals), len(originals), found))


# ---------------------------------------------------------------------------
# 2. WADO: pull every instance back
# ---------------------------------------------------------------------------

sent = {}
for folder, subs, names in os.walk(RELEASE):
    for n in names:
        ds = pydicom.dcmread(os.path.join(folder, n))
        sent[str(ds.SOPInstanceUID)] = ds.PixelData

same_pixels, header_hits, pulled = 0, [], 0
air = defaultdict(list)
lung = defaultdict(list)
for (s_uid, se_uid), sops in sorted(server.items()):
    for sop in sops:
        ds = wado(s_uid, se_uid, sop)
        pulled += 1
        if ds.PixelData == sent.get(sop):
            same_pixels += 1
        pairs = []
        for elem in ds.iterall():
            if elem.tag != 0x7FE00010 and elem.VR != "SQ":
                pairs.append((elem.keyword + "/" + "%08X" % elem.tag, str(elem.value)))
        header_hits += leaks(pairs)
        hu = ds.pixel_array * float(ds.RescaleSlope) + float(ds.RescaleIntercept)
        c = 8
        air[(str(ds.PatientID), s_uid, se_uid)].append(np.mean([hu[:c, :c].mean(), hu[:c, -c:].mean(),
                                                               hu[-c:, :c].mean(), hu[-c:, -c:].mean()]))
        lung[(str(ds.PatientID), s_uid, se_uid)] += list(hu[(hu > -950) & (hu < -400)])

check("instances pulled back with WADO-RS", pulled == len(sent), "%d of %d" % (pulled, len(sent)))
check("served pixels identical to the ones we sent", same_pixels == len(sent), "%d of %d" % (same_pixels, len(sent)))
check("identifying values in served headers", not header_hits, "%d hits %s" % (len(header_hits), header_hits[:3]))

air_rows = []
for n, key in enumerate(sorted(air), 1):
    a = float(np.mean(air[key]))
    lv = np.array(lung[key])
    air_rows.append({"series": n, "pseudonym": key[0], "slices": len(air[key]), "air_hu": round(a, 1),
                     "air_result": "pass" if abs(a + 1000) <= 50 else "FAIL",
                     "lung_mean_hu": round(float(lv.mean()), 1), "lung_sd_hu": round(float(lv.std()), 1)})
check("air within 50 HU of -1000 on served pixels", all(r["air_result"] == "pass" for r in air_rows),
      ", ".join(str(r["air_hu"]) for r in air_rows))


# ---------------------------------------------------------------------------
# write it out
# ---------------------------------------------------------------------------

def write(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


write(os.path.join(OUT, "qido_check.csv"), checks, ["check", "result", "detail"])
write(os.path.join(OUT, "qido_counts.csv"), count_rows,
      ["manifest_study", "manifest_instances", "server_instances", "result"])
write(os.path.join(OUT, "air_check_server.csv"), air_rows,
      ["series", "pseudonym", "slices", "air_hu", "air_result", "lung_mean_hu", "lung_sd_hu"])

for c in checks:
    print("%-4s  %-75s %s" % (c["result"], c["check"], c["detail"][:70]))
