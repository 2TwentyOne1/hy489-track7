"""Work package 3: a FHIR index of what the server holds.

Built from QIDO answers, so the index describes what is actually served, not
what we meant to send. One Patient per pseudonym, one ImagingStudy per study,
one Endpoint for the DICOMweb address. FHIR R5, validated with fhir.resources
(the package Lab 2 used).

    fhir/Patient-<pseudonym>.json
    fhir/ImagingStudy-<pseudonym>-<n>.json
    fhir/Endpoint-orthanc-dicomweb.json
    outputs/fhir_check.csv     validation, references and counts

Run from the project folder, after upload.py:
    python src/fhir_index.py
"""

import csv
import json
import os
import shutil

import requests
from fhir.resources.endpoint import Endpoint
from fhir.resources.imagingstudy import ImagingStudy
from fhir.resources.patient import Patient

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs")
FHIR = os.path.join(ROOT, "fhir")
BASE = "http://localhost:8042/dicom-web"
AUTH = ("orthanc", "orthanc")

DCM = "http://dicom.nema.org/resources/ontology/DCM"
SNOMED = "http://snomed.info/sct"
SEX = {"M": "male", "F": "female", "O": "other"}


def qido(path, **params):
    r = requests.get(BASE + path, params=params, headers={"Accept": "application/dicom+json"},
                     auth=AUTH, timeout=30)
    r.raise_for_status()
    return r.json() if r.content else []


def val(obj, tag, default=""):
    v = obj.get(tag, {}).get("Value", [default])
    return v[0] if v else default


def fhir_date(d):
    return "%s-%s-%s" % (d[:4], d[4:6], d[6:8]) if len(d) == 8 else None


# ---------------------------------------------------------------------------
# 1. build the resources from QIDO
# ---------------------------------------------------------------------------

endpoint = {
    "resourceType": "Endpoint",
    "id": "orthanc-dicomweb",
    "status": "active",
    "name": "HY-489 Track 7 Orthanc, DICOMweb",
    "connectionType": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/endpoint-connection-type",
                                    "code": "dicom-wado-rs"}]}],
    "address": BASE,
}

patients, studies = {}, []
qido_instances = 0
count = {}
for st in sorted(qido("/studies", includefield=["all", "00081030"]), key=lambda s: (val(s, "00100020"), val(s, "00080020"))):
    pseudo = val(st, "00100020")
    study_uid = val(st, "0020000D")
    count[pseudo] = count.get(pseudo, 0) + 1

    if pseudo not in patients:
        patients[pseudo] = {
            "resourceType": "Patient",
            "id": pseudo,
            # tells any reader this record is pseudonymised
            "meta": {"security": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ObservationValue",
                                   "code": "PSEUDED", "display": "pseudonymized"}]},
            "identifier": [{"system": "urn:hy489:track7:pseudonym", "value": pseudo}],
            "gender": SEX.get(val(st, "00100040"), "unknown"),
        }

    series_list = []
    n_inst = 0
    for se in qido("/studies/%s/series" % study_uid, includefield="all"):
        se_uid = val(se, "0020000E")
        inst = qido("/studies/%s/series/%s/instances" % (study_uid, se_uid), includefield="all")
        inst.sort(key=lambda i: int(val(i, "00200013", 0)))
        n_inst += len(inst)
        series_list.append({
            "uid": se_uid,
            "number": int(val(se, "00200011", 0)),
            "modality": {"coding": [{"system": DCM, "code": val(se, "00080060")}]},
            "description": val(se, "0008103E") or "CT",
            "numberOfInstances": len(inst),
            "bodySite": {"concept": {"coding": [{"system": SNOMED, "code": "51185008",
                                                 "display": "Thoracic structure"}]}},
            "instance": [{"uid": val(i, "00080018"),
                          "sopClass": {"system": "urn:ietf:rfc:3986", "code": "urn:oid:" + val(i, "00080016")},
                          "number": int(val(i, "00200013", 0))} for i in inst],
        })
    qido_instances += n_inst

    studies.append({
        "resourceType": "ImagingStudy",
        "id": "%s-%d" % (pseudo, count[pseudo]),
        "identifier": [{"system": "urn:dicom:uid", "value": "urn:oid:" + study_uid}],
        "status": "available",
        "modality": [{"coding": [{"system": DCM, "code": "CT"}]}],
        "subject": {"reference": "Patient/" + pseudo},
        "started": fhir_date(val(st, "00080020")),     # shifted per patient, like the DICOM date
        "endpoint": [{"reference": "Endpoint/orthanc-dicomweb"}],
        "numberOfSeries": len(series_list),
        "numberOfInstances": n_inst,
        "description": val(st, "00081030") or None,
        "series": series_list,
    })
    studies[-1] = {k: v for k, v in studies[-1].items() if v is not None}   # FHIR allows no empty strings


# ---------------------------------------------------------------------------
# 2. validate, check references and counts, write
# ---------------------------------------------------------------------------

checks = []


def check(name, ok, detail=""):
    checks.append({"check": name, "result": "pass" if ok else "FAIL", "detail": detail})


errors = []
for res, model in [(endpoint, Endpoint)] + [(p, Patient) for p in patients.values()] + \
        [(s, ImagingStudy) for s in studies]:
    try:
        model.model_validate(res)
    except Exception as e:
        errors.append("%s/%s: %s" % (res["resourceType"], res["id"], str(e).splitlines()[0]))
check("every resource validates (fhir.resources, R5)", not errors,
      "%d resources, %d errors %s" % (1 + len(patients) + len(studies), len(errors), errors[:2]))

ids = {"Patient/" + p for p in patients} | {"Endpoint/orthanc-dicomweb"}
broken = [s["id"] for s in studies if s["subject"]["reference"] not in ids
          or any(e["reference"] not in ids for e in s["endpoint"])]
check("every reference points to a resource we wrote", not broken, ", ".join(broken) or "none")

bad = [s["id"] for s in studies if s["numberOfInstances"] != sum(x["numberOfInstances"] for x in s["series"])
       or s["numberOfSeries"] != len(s["series"])]
check("study counts add up from the series", not bad, ", ".join(bad) or "none")

manifest = [r for r in csv.DictReader(open(os.path.join(OUT, "manifest.csv"), encoding="utf-8"))
            if r["decision"] == "include"]
total = sum(s["numberOfInstances"] for s in studies)
check("one ImagingStudy per served study, instances match the manifest",
      len(studies) == len({r["study_uid"] for r in manifest}) and total == len(manifest),
      "%d studies, %d instances (manifest %d)" % (len(studies), total, len(manifest)))

text = json.dumps(studies + list(patients.values()))
leaked = sorted({r["patient_id"] for r in manifest if r["patient_id"] in text} |
                {r["study_uid"] for r in manifest if r["study_uid"] in text} |
                {r["study_date"] for r in manifest if r["study_date"] in text.replace("-", "")})
check("no original PatientID, UID or study date in the FHIR files", not leaked, ", ".join(leaked) or "none")

if os.path.exists(FHIR):
    shutil.rmtree(FHIR)
os.makedirs(FHIR)
for res in [endpoint] + list(patients.values()) + studies:
    with open(os.path.join(FHIR, "%s-%s.json" % (res["resourceType"], res["id"])), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)

with open(os.path.join(OUT, "fhir_check.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["check", "result", "detail"])
    w.writeheader()
    w.writerows(checks)

for c in checks:
    print("%-4s  %-66s %s" % (c["result"], c["check"], c["detail"][:70]))
print("\nwrote %d files to fhir/" % (1 + len(patients) + len(studies)))
