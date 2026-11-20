# Curation log

Version 1, 19 November. Made by running `src/curate.py` on the Lab 4 archive. You can check every number in `outputs/manifest.csv`, `outputs/series.csv` and `outputs/air_check.csv`.

## In short

| | archive | kept |
|---|---|---|
| files on disk | 85 | |
| DICOM instances | 84 | 47 |
| patients | 9 | 3 |
| studies | 10 | 4 (S1, S2, S8, S9) |
| series | 12 | 4 |

All four kept series are axial chest CTs from our hospital. S1 and S8 are the same patient, 49 days apart.

S1 to S10 is just the order the studies first show up on disk. The manifest has the real UIDs.

## The 13 defects

| # | Problem | Where | What we did | Why |
|---|---|---|---|---|
| 1 | Two patients in one study: 4 of the 12 slices have someone else's ID and name | S6, abdomen CT, img_0046–0049 | **Dropped** the whole study | It's an abdomen, so it's out anyway. And we couldn't tell whose body those slices show. |
| 2 | Two files with the same SOPInstanceUID but different pixels | S8, img_0054 and img_0063 | **Dropped** img_0063, **kept** img_0054 | img_0063 is DERIVED, made later. img_0054 is the original from the scanner. Two images under one ID would be a mess. |
| 3 | Chest X-ray stored inverted (MONOCHROME1) | S3 | **Dropped** | Not CT. Still worth knowing for anyone else who uses the archive. |
| 4 | RescaleIntercept missing, so air reads +24 instead of -1000 | S8, all 12 slices | **Fixed**: intercept set to -1024 | It's off by exactly 1024, and every other CT from the same scanner uses -1024. Air reads -999.8 after the fix. We fix the de-identified copy, not the original. |
| 5 | Uneven slice gaps (one 10 mm, the rest 5 mm), and SliceThickness says 3 mm while SpacingBetweenSlices says 5 mm | S2 | **Kept**, flagged | In 2D a missing slice doesn't change what we measure. We take spacing from ImagePositionPatient, not the tags. A 3D study would drop it. |
| 6 | No PixelSpacing, so nothing can be measured in mm | S4, MR brain | **Dropped** | It's MR, so it's out anyway. |
| 7 | The same chest protocol written four ways ("CT CHEST W/O CONTRAST", "Chest CT", "ct chest w/o", "CT  CHEST WO CONTRAST") | S1, S2, S8, S9 | **Kept**. The rule ignores descriptions | The rule uses coded tags: Modality, BodyPartExamined, ImageType. The descriptions get removed in de-identification anyway. |
| 8 | Patient's name drawn into the pixels (BurnedInAnnotation = YES) | S7, screen capture | **Dropped** | Not CT. More importantly, it must never reach the server. Editing the header doesn't remove a name from the pixels. |
| 9 | File cut off in the middle of the pixels | S9, img_0071 | **Dropped** img_0071, **kept** the other 11 with a flag | The header opens but the image doesn't. 11 slices still work in 2D. The manifest shows 12 were sent and 11 arrived. |
| 10 | A text file in the archive (`misc/transfer_notes.txt`) | misc/ | **Dropped**, it's not an image | It's the migration notes. It stays in the manifest so the file count adds up (85 = 84 + 1). |
| 11 | A patient from another hospital who isn't in our cohort | S10, 8 slices | **Dropped** | No cohort record, so no smoking status. And it's Venizeleio's scan, not ours to hand over. |
| 12 | Header doesn't match the cohort: one patient's sex differs, another's surname is AKH instead of AKI | S3 (sex), S5 (surname) | **Dropped**, but only because they aren't CT | It doesn't change the collection, but rule 7 would have caught them anyway. A looser match could keep them, but then a person has to check each one. |
| 13 | Same PatientID with two spellings of the name, one with a middle "G" | P0, S1 and S8 | **Kept**, flagged | Same ID, birth date, sex and hospital, so it's one person. The name gets removed, and both studies get the same pseudonym because it comes from the PatientID. |

Also dropped, but not on the defect list:

- the scout in S1 (img_0013): not a slice
- the structured report in S1 (img_0084): no image, and it has free text
- the ultrasound in S5: not CT

## Air check

We average four 8×8 corners on every slice. The corners are air, so they should read -1000.

| Study | Series | Slices | Intercept in file | Air as stored | Air after fix | Result |
|---|---|---|---|---|---|---|
| S1 | AXIAL 5MM | 12 | -1024 | -999.9 | -999.9 | pass |
| S2 | CHEST AXIAL | 12 | -1024 | -1000.2 | -1000.2 | pass |
| S6 | ABDOMEN PORTAL | 12 | -1024 | -1000.1 | -1000.1 | pass (dropped for other reasons) |
| S8 | CHEST 5MM AXIAL | 12 | missing | **24.2** | -999.8 | pass after fix |
| S9 | Chest axial 5mm | 11 | -1024 | -999.7 | -999.7 | pass |
| S10 | AXIAL | 8 | -1024 | -1000.3 | -1000.3 | pass (dropped for other reasons) |

We allow ±50 HU. That's wide on purpose: we're checking that the calibration is there at all, not grading the scanner. Everything lands within about 0.5 HU, except S8 before the fix.

## Still to agree on

- Are we fine with 2D? If the group says 3D, we lose S2 and S9 and have one patient left.
- Contrast: we assume "Chest CT" in S2 means no contrast. Should the release say so?
- We use an exact match to the cohort. Fine here, but a real hospital would need a person to check near matches. We should write that down.
- After de-identification, run the air check again on the new files, and later on what Orthanc sends back.
