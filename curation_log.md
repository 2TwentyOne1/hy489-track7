# Curation log

First version, 19 November. It comes from `src/curate.py` run on the Lab 4 archive. Every number here can be checked in `outputs/manifest.csv`, `outputs/series.csv` and `outputs/air_check.csv`.

## The short version

| | archive | kept |
|---|---|---|
| files on disk | 85 | |
| DICOM instances | 84 | 47 |
| patients | 9 | 3 |
| studies | 10 | 4 (S1, S2, S8, S9) |
| series | 12 | 4 |

Every kept series is an axial chest CT from our own hospital. S1 and S8 are the same patient, scanned 49 days apart.

The studies are numbered S1 to S10 in the order they first appear on disk. The manifest has the real UIDs next to each number.

## The thirteen defects

| # | What it is | Where | Decision | Why |
|---|---|---|---|---|
| 1 | Two patients in one study. 4 of the 12 slices carry a different PatientID and name | S6, abdominal CT, img_0046–0049 | **Exclude** the whole study | It's an abdomen and not a chest, so it's out anyway. Even if it weren't, we'd have no way to know whose body the other slices show. |
| 2 | Two files with the same SOPInstanceUID and different pixels | S8, img_0054 and img_0063 | **Exclude** img_0063, **keep** img_0054 | img_0063 is DERIVED\SECONDARY, so somebody made it later. img_0054 is the ORIGINAL the scanner wrote. Keeping both would put two different images under one ID. |
| 3 | Chest X-ray stored MONOCHROME1 (inverted) | S3 | **Exclude** | It's not CT. Nothing to fix for this study, but anyone reusing the archive has to know about it. |
| 4 | RescaleIntercept missing, so air reads +24 HU instead of -1000 | S8, all 12 slices | **Repair**: set the intercept to -1024 | The difference is exactly 1024, and every other CT from the same scanner (CT01) uses -1024. After the repair air reads -999.8. The original files aren't touched; the fix goes into the de-identified copy. |
| 5 | Slice gaps aren't even. One gap is 10 mm where the rest are 5 mm, and SliceThickness says 3 mm while SpacingBetweenSlices says 5 mm | S2 | **Keep with a flag** | The analysis is 2D, so a missing position between slices 6 and 7 doesn't change anything we measure. We use ImagePositionPatient for spacing and not the tags. A 3D study would have to drop it. |
| 6 | No PixelSpacing, so nothing can be measured in mm | S4, MR brain | **Exclude** | It's MR and not CT, so it's out anyway. To use it someone at the scanner would have to tell us the field of view. |
| 7 | The same chest protocol has four different descriptions ("CT CHEST W/O CONTRAST", "Chest CT", "ct chest w/o", "CT  CHEST WO CONTRAST") | S1, S2, S8, S9 | **Keep**, and the rule ignores the description | The rule uses Modality, BodyPartExamined and ImageType, which are coded. The descriptions are dropped by the de-identification anyway. |
| 8 | Patient's name drawn into the pixels (BurnedInAnnotation = YES) | S7, screen capture | **Exclude** | It's not CT. The bigger point: this file must never go near the server, because no header edit removes a name from pixels. |
| 9 | File cut off in the middle of the pixel data | S9, img_0071 | **Exclude** img_0071, **keep** the other 11 slices with a flag | The header reads fine but the image doesn't exist. The series is still usable in 2D. The manifest lists the file, so whoever gets the collection knows there were 12 and 11 arrived. |
| 10 | A text file in the archive (`misc/transfer_notes.txt`) | misc/ | **Exclude**, it's not an instance | It's the migration notes. Kept in the manifest so the count of files on disk adds up (85 = 84 + 1). |
| 11 | Outside referral: a patient who isn't in our cohort, scanned at another hospital | S10, 8 slices | **Exclude** | There's no cohort record, so no smoking status. Also, the images were made at Venizeleio and we're not the ones who should be handing them to a research group. |
| 12 | Header doesn't match the cohort: one patient's sex is different, another's surname is spelled AKH instead of AKI | S3 (sex), S5 (surname) | **Exclude**, but only because they're not CT | Both are out for other reasons, so it doesn't change the collection. It does show that the exact match in rule 7 would have rejected them even if they were CT. That's a choice: a looser match could have kept them, but then a human has to sign off on each one. |
| 13 | One PatientID with two spellings of the name, one with a middle initial "G" | P0, S1 and S8 | **Keep with a flag** | Same PatientID, same birth date, same sex, same hospital, so it's the same person. The name is dropped by the de-identification. What matters is that both studies get the same pseudonym, and they will, because the pseudonym comes from the PatientID. |

Other things that got excluded and aren't on the list of defects:

- the scout in S1 (img_0013): not a slice
- the structured report in S1 (img_0084): no pixels, and it has free text in it
- the ultrasound in S5: not CT

## Air check

Mean of the four 8×8 pixel corners on every slice. The corners of these phantoms are air, so they should read -1000.

| Study | Series | Slices | Intercept in file | Air as stored | Air after repair | Result |
|---|---|---|---|---|---|---|
| S1 | AXIAL 5MM | 12 | -1024 | -999.9 | -999.9 | pass |
| S2 | CHEST AXIAL | 12 | -1024 | -1000.2 | -1000.2 | pass |
| S6 | ABDOMEN PORTAL | 12 | -1024 | -1000.1 | -1000.1 | pass (excluded for other reasons) |
| S8 | CHEST 5MM AXIAL | 12 | missing | **24.2** | -999.8 | pass after repair |
| S9 | Chest axial 5mm | 11 | -1024 | -999.7 | -999.7 | pass |
| S10 | AXIAL | 8 | -1024 | -1000.3 | -1000.3 | pass (excluded for other reasons) |

The tolerance is ±50 HU. That's wide on purpose: we're checking that the calibration is there at all, not grading the scanner. Every series lands within about 0.5 HU, apart from S8 before the repair.

## Still to decide as a team

- Are we happy with 2D? If the radiomics group says 3D, we lose S2 and S9 and end up with one patient.
- Contrast: we're assuming "Chest CT" in S2 means no contrast. Should we flag it in the release so the group knows?
- The rule says "exact" link to the cohort. Fine here, but write down that a real hospital would need a person to check near matches.
- After de-identification (WP2), run the air check again on the de-identified files, and later on what Orthanc sends back (that's one of the "going further" items).
