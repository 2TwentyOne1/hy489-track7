# Study purpose and inclusion rule

## The purpose

The research group wants to look at **lung texture on chest CT in adults**, and see if it's different between smokers and non-smokers.

In practice: on every axial slice, take the Hounsfield units (HU) inside the lungs and work out a few simple numbers, like the mean, the spread and some basic texture features. Do that slice by slice and then average per series.

It's a 2D, slice-by-slice analysis, not a 3D one. We chose that on purpose. Two of the four chest CTs we can use each have a slice missing in the middle. 2D features don't care about the gap between slices, but 3D features do.

For each patient the study needs three clinical variables and nothing else:

- age on the day of the scan
- sex
- smoking status at the time of the scan

The data is synthetic, and in the end we keep 4 series from 3 patients. That's enough to build and test the whole pipeline. It's nowhere near enough to answer the question, and we won't pretend it is.

## The inclusion rule

An instance goes into the collection only if all of the points below are true. `src/curate.py` checks them in this order, and the first one that fails is the reason written in `outputs/manifest.csv`.

1. **It is a DICOM file.**
2. **Modality is CT.** HU only means something on CT.
3. **It is not a scout.** ImageType must not contain LOCALIZER. A scout is the flat picture used to plan the scan, not a slice through the patient.
4. **It is an original image.** ImageType must start with ORIGINAL. A DERIVED or SECONDARY image was made by someone after the scan, and we can't tell what they did to it.
5. **Body part is CHEST.** We use BodyPartExamined and not the study description. The description is free text, and in this archive the same chest protocol is written four different ways.
6. **The study belongs to one patient.** If two people are filed under one study, we can't trust which slices are whose.
7. **The patient links to the cohort exactly**, on surname, first name, birth date and sex. Without that we have no smoking status, so the images are no use for this study.
8. **The pixels decode.**
9. **PixelSpacing is present.** Texture numbers depend on the size of a pixel, so we need it in mm.
10. **Air reads -1000 HU, give or take 50.** It is measured in the four corners of every slice. If air is wrong, every HU value in the series is wrong. The one repair we allow is putting back a missing RescaleIntercept (defect 4 in the curation log).
11. **The patient is 18 or older** on the day of the scan.

Some problems don't exclude a series but do get a flag in the manifest:

- uneven gaps between slices
- a slice missing from the series
- SliceThickness not matching SpacingBetweenSlices
- a duplicate copy that we dropped
- the same patient with two spellings of their name

## Things we decided not to require, and why

**Contrast.** Ideally we'd only take scans without contrast, because contrast changes the HU in the lungs' blood vessels. No file has a contrast tag (ContrastBolusAgent). Three of the four descriptions say "without contrast", and the fourth just says "Chest CT". The Lab 4 notes say all four are the same protocol, so we keep it. That is an assumption and it is written down here. On real data we would ask the radiographers or read the protocol from the scanner.

**A complete series.** A 3D study would need every slice. A 2D study can lose one slice and still measure the others, so we keep those series and flag them. If the group later wants 3D features, S2 and S9 have to go and only P0's two scans are left.

## What this means for the de-identification profile (WP2)

The study needs:

- everything that turns pixels into HU and mm: RescaleSlope, RescaleIntercept, PixelSpacing, SliceThickness, ImagePositionPatient, ImageOrientationPatient
- age and sex, but not the birth date
- the gap in time between one patient's scans (P0 has two, 49 days apart), so dates can move but must move by the same amount for each patient

It does not need names, IDs, birth dates, the hospital or the station name, the referring doctor, accession numbers, or the free-text descriptions.
