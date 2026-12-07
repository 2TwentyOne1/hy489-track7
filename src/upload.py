"""Work package 3: upload the release to Orthanc with STOW-RS.

Sends every file in release/ to the server, one request per study. Refuses
to send a file that does not say PatientIdentityRemoved = YES or whose
PatientID is not one of our pseudonyms. Orthanc keeps whatever it receives,
so this check happens before anything leaves the laptop.

    outputs/stow.csv    one row per study: files sent, stored, failed

Run from the project folder, with Orthanc up (cd serve; docker compose up -d):
    python src/upload.py
"""

import csv
import os
import sys
import uuid
from collections import defaultdict

import pydicom
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RELEASE = os.path.join(ROOT, "release")
OUT = os.path.join(ROOT, "outputs")
BASE = "http://localhost:8042/dicom-web"
AUTH = ("orthanc", "orthanc")      # the local dev login from serve/docker-compose.yml
PREFIX = "HY489-P-"

# 1. collect the files and check each one before sending anything
by_study = defaultdict(list)
for folder, subs, names in os.walk(RELEASE):
    subs.sort()
    for n in sorted(names):
        path = os.path.join(folder, n)
        ds = pydicom.dcmread(path, stop_before_pixels=True)
        if str(ds.get("PatientIdentityRemoved", "")) != "YES" or not str(ds.PatientID).startswith(PREFIX):
            sys.exit("not de-identified, refusing to upload anything: " + path)
        by_study[(str(ds.PatientID), str(ds.StudyInstanceUID))].append(path)

if not by_study:
    sys.exit("release/ is empty. Run src/deidentify.py first.")

# 2. one STOW-RS request per study: a multipart/related body, one part per file
rows = []
for (pseudo, study_uid), paths in sorted(by_study.items()):
    boundary = "hy489-" + uuid.uuid4().hex
    body = b""
    for p in paths:
        with open(p, "rb") as f:
            body += b"--" + boundary.encode() + b"\r\nContent-Type: application/dicom\r\n\r\n" + f.read() + b"\r\n"
    body += b"--" + boundary.encode() + b"--\r\n"
    headers = {"Content-Type": 'multipart/related; type="application/dicom"; boundary=' + boundary,
               "Accept": "application/dicom+json"}
    r = requests.post(BASE + "/studies", data=body, headers=headers, auth=AUTH, timeout=60)
    answer = r.json() if r.content else {}
    stored = len(answer.get("00081199", {}).get("Value", []))   # ReferencedSOPSequence
    failed = len(answer.get("00081198", {}).get("Value", []))   # FailedSOPSequence
    rows.append({"pseudonym": pseudo, "study_uid": study_uid, "files_sent": len(paths),
                 "stored": stored, "failed": failed, "http": r.status_code})

with open(os.path.join(OUT, "stow.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["pseudonym", "study_uid", "files_sent", "stored", "failed", "http"])
    w.writeheader()
    w.writerows(rows)

for r in rows:
    print("%s  sent %2d  stored %2d  failed %d  HTTP %d"
          % (r["pseudonym"], r["files_sent"], r["stored"], r["failed"], r["http"]))
print("total: sent %d, stored %d, failed %d"
      % (sum(r["files_sent"] for r in rows), sum(r["stored"] for r in rows), sum(r["failed"] for r in rows)))
