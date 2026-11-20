# Study purpose and inclusion rule

## What the study is

A research group wants to know if **lung texture on chest CT** looks different in adult smokers and non-smokers.

On each axial slice they take the HU values inside the lungs, work out a few simple numbers (mean, spread, some basic texture), and average them per series.

The analysis is 2D, one slice at a time. We picked that on purpose. Two of our four chest CTs have a slice missing in the middle, and that matters in 3D but not in 2D.

For each patient the study needs only:

- age on the day of the scan
- sex
- smoking status at the time of the scan

We end up with 4 series from 3 patients, all synthetic. That's enough to build and test everything, but far too few to answer the question, and we won't pretend otherwise.

## What gets in

An image goes in only if all of these are true. `src/curate.py` checks them in this order and writes the first one that fails into `outputs/manifest.csv`.

1. **It's a DICOM file.**
2. **It's CT.** HU only makes sense on CT.
3. **It's not a scout.** ImageType has no LOCALIZER. A scout is the flat overview picture used to plan the scan.
4. **It's an original image.** ImageType starts with ORIGINAL. A DERIVED image was made later by someone, and we can't tell what they changed.
5. **Body part is CHEST.** We go by BodyPartExamined, not the description. The description is free text, and the same protocol is written four different ways in this archive.
6. **Only one patient in the study.** If two people are mixed in one study, we can't tell whose slices are whose.
7. **The patient matches the cohort exactly** on surname, first name, birth date and sex. No match means no smoking status, so the images are no use to us.
8. **The pixels open.**
9. **PixelSpacing is there.** Texture depends on pixel size, so we need it in mm.
10. **Air reads -1000 HU, give or take 50**, in the four corners of every slice. If air is off, every HU value is off. The only fix we allow is putting back a missing RescaleIntercept (defect 4).
11. **The patient is 18 or older** on the day of the scan.

Some problems don't keep a series out, but we flag them in the manifest:

- uneven gaps between slices
- a slice missing from the series
- SliceThickness not matching SpacingBetweenSlices
- a duplicate copy we dropped
- the same patient with two spellings of the name

## What we didn't require

**No contrast.** Contrast changes HU in the lung vessels, so ideally we'd only take scans without it. No file has a contrast tag. Three descriptions say "without contrast" and the fourth just says "Chest CT". The Lab 4 notes say all four are the same protocol, so we keep it. That's an assumption and we're writing it down. With real data we'd ask the radiographers.

**Every slice present.** 3D would need every slice. 2D can lose one and still measure the rest, so we keep those series with a flag. If the group wants 3D later, S2 and S9 go and only P0's two scans are left.

## What this means for de-identification (WP2)

Keep:

- everything that turns pixels into HU and mm: RescaleSlope, RescaleIntercept, PixelSpacing, SliceThickness, ImagePositionPatient, ImageOrientationPatient
- age and sex, but not the birth date
- the time between one patient's scans (P0 has two, 49 days apart). Dates can move, but by the same amount for everything from one patient.

Drop: names, IDs, birth dates, the hospital and station name, the referring doctor, accession numbers and the free-text descriptions.
