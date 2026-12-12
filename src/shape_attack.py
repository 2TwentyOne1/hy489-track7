"""Work package 2: the Lab 5 shape attack, rerun on our release.

The attacker holds the hospital's archive and tries to tell which released
study is which. Lab 5 gave them each study's modalities, number of series and
number of instances (its "shape"). Here we also try what else our release
keeps (sex and age), and one change that makes shapes less unique: cutting
every series to the length of the shortest one, and age in 20-year bands.

We assume the attacker knows everything we publish, so they apply our
inclusion rule (and our cut, when we make it) to their own copy first.

A released study counts as re-identified when exactly one archive study has
the same fingerprint and it is the right one. The key (key/uid_map.csv) is
only used to score the guesses.

    outputs/attack.csv
    outputs/attack_cost.csv    what the 11-slice cut costs

Run from the project folder, after deidentify.py:
    python src/shape_attack.py
"""

import csv
import os
import sys
from collections import defaultdict
from datetime import date

import pydicom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVE = os.path.join(ROOT, "..", "hy489", "labs", "lab04", "data", "archive")
if len(sys.argv) > 1:
    ARCHIVE = sys.argv[1]
OUT = os.path.join(ROOT, "outputs")
RELEASE = os.path.join(ROOT, "release")


def age_at(birth, when):
    b = date(int(birth[:4]), int(birth[4:6]), int(birth[6:8]))
    w = date(int(when[:4]), int(when[4:6]), int(when[6:8]))
    return w.year - b.year - ((w.month, w.day) < (b.month, b.day))


def studies(paths):
    """One entry per StudyInstanceUID: modalities, series, instances, sex, age, date, patient."""
    out = defaultdict(lambda: {"mod": set(), "series": defaultdict(int)})
    for p in paths:
        try:
            ds = pydicom.dcmread(p, stop_before_pixels=True)
        except Exception:
            continue
        s = out[str(ds.StudyInstanceUID)]
        s["mod"].add(str(ds.Modality))
        s["series"][str(ds.SeriesInstanceUID)] += 1
        s["patient"] = str(ds.PatientID)
        s["sex"] = str(ds.get("PatientSex", ""))
        s["date"] = str(ds.get("StudyDate", ""))
        if ds.get("PatientAge"):
            s["age"] = int(str(ds.PatientAge)[:3])
        else:
            s["age"] = age_at(str(ds.PatientBirthDate), s["date"])
        s["age_band"] = s["age"] // 20 * 20
    return out


def fingerprint(s, cut=None, extra=()):
    counts = sorted(s["series"].values())
    if cut:
        counts = [min(n, cut) for n in counts]
    return (",".join(sorted(s["mod"])), len(counts), sum(counts)) + tuple(s[e] for e in extra)


def attack(released, reference, truth, cut=None, extra=()):
    index = defaultdict(list)
    for uid, s in reference.items():
        index[fingerprint(s, cut, extra)].append(uid)
    res = {"re-identified": 0, "wrong match": 0, "ambiguous": 0, "no match": 0, "patient pinned": 0}
    for uid, s in released.items():
        cands = index.get(fingerprint(s, cut, extra), [])
        right = truth[uid]
        if len(cands) == 1:
            res["re-identified" if cands[0] == right else "wrong match"] += 1
        elif cands:
            res["ambiguous"] += 1
        else:
            res["no match"] += 1
        # even if the study is ambiguous, all candidates may be the same person
        if cands and {reference[c]["patient"] for c in cands} == {reference[right]["patient"]}:
            res["patient pinned"] += 1
    return res


# ---------------------------------------------------------------------------
# the three sets: whole archive, archive after our rule, our release
# ---------------------------------------------------------------------------

archive_files = []
for folder, subs, names in os.walk(ARCHIVE):
    archive_files += [os.path.join(folder, n) for n in names]
kept_files = [os.path.join(ARCHIVE, r["file"])
              for r in csv.DictReader(open(os.path.join(OUT, "manifest.csv"), encoding="utf-8"))
              if r["decision"] == "include"]
release_files = []
for folder, subs, names in os.walk(RELEASE):
    release_files += [os.path.join(folder, n) for n in names]

whole = studies(archive_files)
ruled = studies(kept_files)
released = studies(release_files)

new_to_old = {r["new_uid"]: r["original_uid"]
              for r in csv.DictReader(open(os.path.join(ROOT, "key", "uid_map.csv"), encoding="utf-8"))}
truth = {uid: new_to_old[uid] for uid in released}

cut = min(n for s in released.values() for n in s["series"].values())
total = sum(sum(s["series"].values()) for s in released.values())
lost = sum(n - cut for s in released.values() for n in s["series"].values())

scenarios = [
    ("Lab 5 attack: shape, against the whole archive", whole, None, ()),
    ("shape, attacker applies our inclusion rule first", ruled, None, ()),
    ("shape + study date (ours are shifted)", ruled, None, ("date",)),
    ("shape + sex + age, which we keep", ruled, None, ("sex", "age")),
    ("change: every series cut to %d slices, shape" % cut, ruled, cut, ()),
    ("change: cut to %d slices, shape + sex + age" % cut, ruled, cut, ("sex", "age")),
    ("change: age in 20-year bands, shape + sex + band", ruled, None, ("sex", "age_band")),
    ("both changes: cut + sex + 20-year band", ruled, cut, ("sex", "age_band")),
]

rows = []
for name, ref, c, extra in scenarios:
    r = attack(released, ref, truth, c, extra)
    r = {"scenario": name, "released studies": len(released), **r}
    rows.append(r)

fields = ["scenario", "released studies", "re-identified", "wrong match", "ambiguous",
          "no match", "patient pinned"]
with open(os.path.join(OUT, "attack.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)

with open(os.path.join(OUT, "attack_cost.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["change", "slices_dropped", "slices_total", "percent"])
    w.writerow(["cut every series to %d slices" % cut, lost, total, round(100.0 * lost / total, 1)])

print("%-52s %5s %5s %5s %5s %7s" % ("", "reid", "wrong", "ambig", "none", "pinned"))
for r in rows:
    print("%-52s %5d %5d %5d %5d %7d" % (r["scenario"], r["re-identified"], r["wrong match"],
                                         r["ambiguous"], r["no match"], r["patient pinned"]))
print("\nout of %d released studies, %d patients" % (len(released), len({s["patient"] for s in released.values()})))
print("cost of the cut: %d of %d slices dropped (%.0f%%)" % (lost, total, 100.0 * lost / total))
