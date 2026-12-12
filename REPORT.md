# An imaging research collection: chest CT for a lung texture study

**Track:** 7 · **Group:** Αλέξανδρος Κυριακίδης (AM ______), Βλάσης Παπαδόπουλος (AM ______), Πελοπίδας Ντόλας (AM ______) · **Date:** 13 December 2026

Every number in this report is in a file in `outputs/`, and the README says which script writes each file.

## 0. Summary

A radiomics group wants chest CT to compare lung texture in adult smokers and non-smokers. We asked what that study needs from the Lab 4 archive, and how much re-identification risk comes with keeping it.

An inclusion rule kept 47 of 84 instances, from 3 patients. A profile justified row by row from PS3.15 Annex E de-identified them, with keyed pseudonyms and per-patient date shifts. We served them from Orthanc over DICOMweb, indexed them with FHIR, and attached age, sex and smoking status through the pseudonym.

No identifying value survives: the leak scan finds 0 of 202 values, and QIDO answers contain none. The Lab 5 shape attack finds at most 1 of 4 studies. But the sex and age the study needs point every study to the right patient for anyone holding the hospital's records, so the collection is pseudonymous, not anonymous. The quality label is grade E, because every smoking status was recorded 2.8 to 10 years before the scan.

The limit to know: 3 synthetic patients and 1 smoker test the pipeline, but they can't answer the question.

# Part I: the technical work

## 1. The question

What does a lung texture study on adult chest CT need from the images, and how much re-identification risk comes with keeping it?

The study is for a radiomics research group. It compares lung texture on chest CT between adult smokers and non-smokers. On each axial slice it takes the HU values inside the lungs, works out simple numbers like the mean and spread, and averages them per series. So it needs chest CT with correct HU values and pixel sizes. For each scan it also needs the patient's age, sex and smoking status.

This matters because the hospital has to decide what to hand over. Every attribute the study needs is one more thing an attacker can use, and the brief reminds us that Lab 5 matched 7 of 10 released studies on their shape alone. Our question puts the study's needs and that risk side by side.

The question is the same as in our plan.

## 2. The data

We used three files from the course repository:
- `labs/lab04/data/archive/`: 85 files, of which 84 are DICOM instances from 9 patients, 10 studies and 12 series, plus the migration notes.
- `labs/lab01/data/patients.csv`: only LAST, FIRST, BIRTHDATE and GENDER, to find each patient in the cohort.
- `labs/lab01/data/observations.csv`: only the rows with LOINC 72166-2, tobacco smoking status.

We didn't use any other cohort column, such as SSN, address, income or ethnicity, or the conditions, medications and encounters. The study doesn't need them.

From the images we use Modality, ImageType and BodyPartExamined for the rule. For the measurements we use RescaleSlope, RescaleIntercept, PixelSpacing, SliceThickness and ImagePositionPatient. PatientSex is kept, and the birth date is used once to work out age before it is removed.

What is wrong with the data, sorted by the Week 7 dimensions (`outputs/manifest.csv`, `curation_log.md`):

- **Completeness.** S8 has no RescaleIntercept, so its pixels aren't in HU. S2 and S9 each miss one slice in the middle. S4 (MR) has no PixelSpacing.
- **Correctness.** One S9 file is cut off in the middle of its pixels. A derived copy in S8 reuses the SOPInstanceUID of another slice. The chest X-ray in S3 is stored inverted.
- **Concordance.** One study (S6) mixes two patients. Two patients' headers disagree with the cohort, one on sex and one on surname. P0 has two spellings of his name. One protocol is written four ways in StudyDescription. S2's SliceThickness says 3 mm while SpacingBetweenSlices says 5 mm.
- **Plausibility.** Air in S8 reads +24 HU instead of -1000.
- **Currency.** The smoking status on record is 2.8 to 10 years older than the scan (`outputs/quality_currency.csv`). For our only smoker it is 10 years old. This affects the question directly: we are comparing smokers and non-smokers using a label that may no longer be true.

## 3. Method

The work runs one way, and nothing goes back:

`curate.py` → `deidentify.py` → `leak_scan.py` → `upload.py` → `check_server.py` → `fhir_index.py` → `clinical.py` → `shape_attack.py` and `quality_label.py`

**Curation (`src/curate.py`).**
- An inclusion rule with 11 conditions, checked in order. The first one that fails is the reason written into the manifest. The rule is in `purpose.md`.
- It uses coded tags (Modality, ImageType, BodyPartExamined) and never the descriptions, which spell one protocol four ways.
- We chose a 2D analysis. In 2D a missing slice costs one slice, so S2 and S9 stay in with a flag. 3D would have left only P0's two scans.
- We match the cohort exactly on surname, first name, birth date and sex. We rejected a looser match, because then a person would have to check every near match.
- Air is measured in four 8 × 8 corners of every slice. The only repair we allow is putting back a missing RescaleIntercept, and only when that brings air to -1000.

**De-identification (`profile.csv`, `src/deidentify.py`).**
- **The profile.** One row per attribute in the kept files. Each row gives the Table E.1-1 code, our action, the option that allows it and a reason.
- **Allow-list.** Anything not in the profile is removed, and so is every private tag. We rejected using the Lab 5 table as it was, because that releases any attribute the table doesn't mention unchanged.
- **Options claimed:** Basic, Clean Pixel Data, Clean Descriptors, Retain Longitudinal Modified Dates and Retain Patient Characteristics.
- **Pseudonyms and UIDs.** Both are HMAC-SHA256 with a secret key, so nobody can test a guess without the key. The pseudonym also goes into PatientName, which PS3.15 allows, so viewers show something useful.
- **Dates.** They move by one offset per patient, between -365 and +365 days and never 0. We rejected removing dates, which would lose the 49 days between P0's scans. We also rejected one offset for the whole archive, which would keep the hospital's calendar.
- **Age and sex.** Age in years on the scan day goes in as PatientAge instead of the birth date. Sex is kept.
- **Descriptions** become CT CHEST and CT CHEST AXIAL.
- **Burned-in text.** Every slice is checked with the Lab 5 text detector before anything is written, and the script stops if it finds any. We rejected blanking regions on CT slices, because that would change the pixels the study measures. The one image with a name drawn into it was a screen capture, and curation already dropped it.
- **The key.** The secret, link table, UID map and crosswalk go in `key/`, never in git. Whoever holds `key/` plays the hospital.

**Leak scan (`src/leak_scan.py`).**
- It collects every name, ID, date and UID from all 84 archive files and searches for each one in every attribute of every released file, file meta and sequences included.
- It also checks private tags, the allow-list, the UIDs, the date gap, the counts and air.
- A self-test plants a surname, a date and a private tag in a copy and checks all three are found.

**Serving (`src/upload.py`, `src/check_server.py`).**
- STOW-RS, one request per study. The script refuses any file that isn't marked de-identified, because Orthanc keeps whatever it receives.
- The checks use only DICOMweb, the way an outsider would see the server:
  - QIDO with includefield=all for every study, series and instance
  - QIDO searches by real identifiers
  - WADO-RS for every instance

**FHIR (`src/fhir_index.py`).**
- One Patient per pseudonym (pseudonym, sex and a PSEUDED security label), one ImagingStudy per study and one Endpoint for the DICOMweb address.
- It is built from the QIDO answers, not from our own files, so it describes what is actually served. It is validated with `fhir.resources` (R5).

**Clinical file (`src/clinical.py`).**
- It runs on the hospital side because it needs the key.
- For each study it writes age on the scan day, sex, and the last smoking status recorded on or before the scan. There are no dates, names or cohort IDs.

**Attack (`src/shape_attack.py`).**
- **The fingerprint** is Lab 5's: modalities, number of series and number of instances per study. We also try it with what our release keeps (sex, age and the shifted date).
- **The attacker** holds the hospital's archive and knows everything we publish, so they apply our inclusion rule to their own copy first.
- **Scoring.** A guess counts only if it is right, which we check with the key's UID map.
- **Changes tried:** cutting every series to 11 slices, and age in 20-year bands.

**Quality label (`src/quality_label.py`).** The five dimensions and the grading of `lectures/week11/catalogue.py`, with the checks rewritten for images (section 8.2).

**What came from course code.**
- **Our own Lab 5 code (Αλέξανδρος Κυριακίδης's).** The pseudonym, UID remapping, date shift and text detector in `deidentify.py` come from his `pseudonym.py`, `deident.py` and `pixels.py`.
- **The course's `lab05/src/verify.py`** gave the idea of the leak search and the shape fingerprint.
- **The Week 4 compose file** runs Orthanc. We changed the image to `orthancteam/orthanc` because the course image has no ARM build.
- **The Week 11 grading** comes from `catalogue.py`.
- **Our own additions:**
  - the inclusion rule and curation
  - the allow-list profile for this study
  - STOW, QIDO and WADO checks
  - the FHIR index
  - the clinical join
  - the scored attack with its changes
  - the label for images

## 4. Results

**Curation** (`outputs/manifest.csv`, `outputs/series.csv`):

| | archive | kept | on the server |
|---|---|---|---|
| instances | 84 | 47 | 47 |
| series | 12 | 4 | 4 |
| studies | 10 | 4 | 4 |
| patients | 9 | 3 | 3 |

Each of the 13 defects has a decision. S8's intercept is the one repair: air went from +24.2 HU as stored to -999.8 HU (`outputs/air_check.csv`).

**De-identification** (`outputs/deid_summary.csv`, `outputs/deid_actions.csv`). 47 instances released, 59 UIDs remapped, 12 intercepts put back, 0 slices with burned-in text, 0 private tags, and 0 attributes outside the profile.

**Leak scan** (`outputs/leak_scan.csv`). 12 of 12 checks pass:
- 202 identifying values (61 text, 29 dates, 112 UIDs) with 0 hits
- the planted surname, date and private tag all found
- P0's two scans still 49 days apart
- no released study date equal to an original one

**Server** (`outputs/stow.csv`, `outputs/qido_check.csv`, `outputs/qido_counts.csv`). 9 of 9 checks pass:
- 47 sent, 47 stored, 0 failed
- instances per series match the manifest: S1 12/12, S2 12/12, S8 12/12, S9 11/11
- 2,143 QIDO values with 0 identifying hits
- searching by 9 real PatientIDs, 9 surnames, 4 original study UIDs and 4 original dates returns 0 results
- WADO-RS: 47 of 47 retrieved, pixels identical, 0 hits in the headers

**Air** (`outputs/air_check_release.csv`, `outputs/air_check_server.csv`). -1000.2, -999.7, -999.9 and -999.8 HU, the same in the release and on the server.

**FHIR** (`outputs/fhir_check.csv`). 8 resources, 0 validation errors, every reference resolves, 47 instances to match the manifest.

**Clinical file** (`outputs/clinical.csv`). 1 smoker (P0, 37, two scans) and 2 never-smokers (women aged 41 and 52).

**Lung HU** (`outputs/air_check_server.csv`). Mean -799.9 to -800.1 HU and SD 12.1 to 12.2 HU in every series. These are phantoms, so this shows the pipeline works and says nothing about smoking.

**The shape attack** (`outputs/attack.csv`, `outputs/attack_cost.csv`). The table covers all 4 released studies:

| what the attacker compares | re-identified | ambiguous | no match | studies pointing to the right patient |
|---|---|---|---|---|
| shape (Lab 5), whole archive | 0 | 3 | 1 | 0 |
| shape, after our rule | 1 | 3 | 0 | 1 |
| shape + study date | 0 | 0 | 4 | 0 |
| shape + sex + age (as released) | 2 | 2 | 0 | 4 |
| cut to 11 slices: shape | 0 | 4 | 0 | 0 |
| cut to 11 slices: shape + sex + age | 2 | 2 | 0 | 4 |
| 20-year age bands: shape + sex + band | 2 | 2 | 0 | 4 |
| both changes: cut + sex + band | 0 | 4 | 0 | 2 |

What the table shows:
- **Curation already changed the shapes.** The Lab 5 attack gets 0 of 4 against the whole archive.
- **An attacker who applies our rule gets 1 of 4:** S9, the only series with 11 slices.
- **The shifted dates defeat a date attack completely.**
- **The sex and age we keep point all 4 studies to the right patient.** P0's two scans share his sex and age, and the other two patients differ.
- **Cutting every series to 11 slices costs 3 of 47 slices (6.4%) and fixes shape.** On its own it does nothing against sex and age. Age bands on their own do nothing either, because S9 still stands out.
- **Both changes together bring it to 2 of 4.** The two women look alike, but P0 is the only man.

**Quality label** (`outputs/quality_label.csv`). Grade E on the worst dimension (currency) and grade C on the mean (section 8.2).

**Answer to the question.** The images need HU and geometry attributes, and those cost little. The study also needs age, sex and smoking status for each scan. With 3 patients, those let anyone holding the hospital's records re-identify everyone. Coarsening both the shape and the age saves 2 of 4 studies, and the one man is still found. The collection is pseudonymous. What protects it is who gets it and under what rules (sections 7 and 10).

## 5. What did not work

**FHIR failed validation the first time.**
- Orthanc's QIDO with includefield=all leaves StudyDescription out at study level, even though we sent it.
- We passed the empty value into FHIR, FHIR allows no empty strings, and 4 of the 8 resources failed.
- **The fix:** we now ask for the field by its tag (includefield=00081030) and leave out anything that comes back empty.
- We only found this because the index is built from what the server answers.

**The course's Orthanc image didn't run.** The Week 4 compose file uses `jodogne/orthanc-plugins`, which has no ARM build. On our ARM laptop it exits at once. We switched to `orthancteam/orthanc`, from the same authors.

**Our first fix for the attack didn't work.** Cutting series to 11 slices removed the shape signal and changed nothing once sex and age were added. Age bands alone didn't help either. Only both together did anything, and even then the one man is found by sex alone. We tried both changes but didn't apply them to the release. The study needs sex, and banding age to 20 years is coarse for a texture study, so that trade-off is for the research group to decide.

Results we don't trust:
- **The lung HU values** are the same in every patient, because the phantoms are made that way.
- **The smoking status** is 2.8 to 10 years old, so "smoker" and "never smoker" may be wrong at the time of the scan.
- **The leak scan** only finds values we already know are identifiers. Something like a name typed into a free-text field by hand would get past it if we didn't list it.
- **The text detector** only finds text drawn near the brightest value. Text in mid-grey would get past it.

What the code can't handle:
- Compressed pixel data. We only tested uncompressed files.
- Private tags we would want to keep. All of them are removed.
- A patient who isn't an exact cohort match. These are dropped, not reviewed.

## 6. If the data were real

**What would break.**
- A real archive has what this one doesn't: vendor private tags, overlays, text in mid-grey, names inside nested sequences, compressed pixels, and Greek names that tools mangle.
- Our allow-list would still remove unknown attributes, but the text detector and the leak scan would miss things.
- An exact cohort match would fail on transliteration and typos.
- The key, a file on a laptop, would be the weakest point.

**What would change.**
- With hundreds of patients, sex and age would no longer single people out on their own. We would then measure how many patients share each combination of sex, age band and series shape, and set a minimum group size before release.
- Chest CT can show body shape and implants, so we would review images by eye, not only headers.
- The key would move to a key management service run by someone outside the project, with every use logged.

**What we would need before trusting a result on real patients:**
- Hundreds of patients, enough smokers and non-smokers in each age and sex group, and several scanners, with the differences between scanners corrected.
- Smoking status recorded close to the scan, ideally as pack-years.
- Contrast status known from a coded field, not assumed from descriptions.
- Texture features validated on a test set they weren't developed on.
- On the governance side: ethics approval, a DPIA, a data permit or agreement, and a secure place for the group to work (section 7).

# Part II: the data and regulatory package

## 7. Governance

The data is synthetic, so none of these controls were needed for our project. Each paragraph says what we did and what it would have to be on real data.

### 7.1 The controller

The controller is PAGNI University Hospital, Heraklion. It holds the imaging archive and the cohort, and it decides what goes into the release and why. The principal investigator is the head of the radiomics group, played in this project by Βλάσης Παπαδόπουλος. The group becomes a controller for its own analysis once it has the data. The hospital's data protection office holds the key, played here by Αλέξανδρος Κυριακίδης. On real data the hospital's DPO would sign off on the release.

### 7.2 The basis

On real data, the hospital would rely on GDPR Article 6(1)(e), a public hospital's public task. Because this is health data, it would also need Article 9(2)(j), scientific research, with the Article 89 safeguards we built: pseudonymisation, minimisation and dates shifted per patient. Under the EHDS, from 2029, the group would instead apply for a data permit under Article 68, for scientific research under Article 53(1)(e). The study would also need ethics approval and a DPIA. None of this applies to synthetic data.

### 7.3 The access route

The group asks the hospital, or later the health data access body, and an agreement names each person who gets access. Each person gets their own read-only account on the hospital's Orthanc over DICOMweb, and the clinical file is in the same environment. In our project Orthanc runs on a laptop with one shared login and no TLS. On real data it would need TLS, one account per person, no port open to the internet, and an access log someone actually reads. Week 10 showed what happens to a log nobody can keep up with. The group would work inside the hospital's environment and not download the images.

### 7.4 The data

The group gets the 47 de-identified images and the clinical file, joined by one pseudonym: an HMAC of the hospital's PatientID with a secret key. The clinical file holds age, sex and smoking status for each scan, and nothing else. The key, link table, UID map, crosswalk and cohort link stay with the hospital and never leave `key/`. The group never sees them. Our attack shows sex and age still point every study to the right patient for anyone with the hospital's records, so this is personal data, and it is treated as such.

### 7.5 The outputs

Only aggregate results leave, never images or per-patient rows, and the hospital checks each output before release. With 1 smoker, any result split by group describes one person, so no result by group can leave this collection. Week 10's threshold of at least 5 per cell rules it out, and Week 10's differencing attack shows two approved outputs can still isolate a person. On real data, every requested output would be logged with what it released.

### 7.6 The end

At the end of the project the group deletes its copies, and the hospital deletes the release. Orthanc keeps every file it receives in its storage volume, so deleting the release folder isn't enough. The volume and its backups have to be wiped too. For us that is `docker compose down -v`. The key is kept as long as the retention period says, then destroyed. Destroying it doesn't make the data anonymous, because sex, age and shape still point to the patients for anyone who has the archive.

## 8. Dataset description and quality label

### 8.1 Article 77 description

Article 77(1) asks for the source, scope, main characteristics and nature of the data, and the conditions for making it available.

- **Source:** the imaging archive of PAGNI University Hospital (the Lab 4 export) and its patient cohort (Lab 1). It is synthetic, made by the course's generator, not real patients.
- **Scope:** adult chest CT. 3 patients aged 37 to 52 (two women, one man), 4 studies, 4 axial series and 47 instances, with a clinical file of 4 rows.
- **Main characteristics:** CT at 120 kVp from one scanner model, 128 × 128 pixels, 0.7 mm pixel spacing and 5 mm slice spacing, calibrated in HU (`outputs/quality_by_series.csv`). Dates are shifted per patient. It is de-identified with PS3.15 Annex E and five options (`profile.csv`), and indexed in FHIR R5.
- **Nature:** pseudonymised personal health data.
  - The images are "medical imaging studies and related imaging reports", a priority category under Article 14(1)(d). For secondary use that makes them Article 51(1)(a), "electronic health data from EHRs".
  - Smoking status falls under Article 51(1)(b), "data on factors impacting on health".
- **Conditions:** a data permit for scientific research, with access to the pseudonymised data inside the hospital's environment only.

### 8.2 Article 78 quality and utility label

Computed by `src/quality_label.py` with `catalogue.py`'s five dimensions and grades (A at 95, B at 85, C at 70, D at 50, E below). Each dimension scores as its worst check.

| dimension | worst check | worst | grade | mean | grade |
|---|---|---|---|---|---|
| completeness | slices present against the position grid | 95.92% | A | 98.64% | A |
| correctness | all checks at 100% | 100.00% | A | 100.00% | A |
| concordance | SliceThickness equals SpacingBetweenSlices | 74.47% | C | 92.45% | B |
| plausibility | all checks at 100% | 100.00% | A | 100.00% | A |
| currency | smoking status recorded within 1 year before the scan | 0.00% | E | 8.33% | E |
| **label** | **currency** | **0.00%** | **E** | **79.88%** | **C** |

How each dimension is computed, in short (all 18 checks are in `outputs/quality_checks.csv`):
- **Completeness:** slices present against the grid that ImagePositionPatient implies (47 of 49), the attributes the study needs in every instance, and age, sex and smoking status for every study.
- **Correctness:** valid UIDs, CT/CHEST/ORIGINAL, HU units, and sex and smoking values from the allowed lists.
- **Concordance:** SliceThickness against SpacingBetweenSlices (S2 disagrees on 12 slices), slice gaps against SpacingBetweenSlices (41 of 43), SliceLocation against position, and image sex and age against the clinical file.
- **Plausibility:** air within 50 HU of -1000 and lung HU between -950 and -600 on every slice, pixel spacing 0.3 to 1.5 mm, and age 18 to 100.
- **Currency:** how long before the scan the smoking status was recorded (`outputs/quality_currency.csv`). It was 2.8, 6.5, 9.9 and 10.0 years.

Per series, completeness is 92.3% for S2, 91.7% for S9 and 100% for S1 and S8 (`outputs/quality_by_series.csv`).

As in Week 11, the dimensions that score A are the ones the data holder can fix alone. The one that scores E is about the cohort, and only the hospital's clinical process can fix it.

The other Article 78(3) elements:
- **(a) Documentation:** `purpose.md`, `profile.csv`, the manifest and this report. DICOM for the images, FHIR R5 for the index.
- **(c) Quality management:** every file has a recorded decision, and every check is a script anyone can rerun. Our only bias review is saying that the sample is 3 people.
- **(d) Coverage:** 3 adults from one hospital and one scanner model. It doesn't represent any population.
- **(f) Modifications:** linked to the cohort through the pseudonym. One repair, the S8 intercept.

### 8.3 The permit paragraph

The purpose is scientific research under Article 53(1)(e), and point (ii) covers "training, testing and evaluation of algorithms", which is what the group intends.
- **Article 68(1)(b), necessary and proportionate.** We release three clinical variables, no birth dates and no real dates, and only the images that meet the inclusion rule.
- **Article 68(1)(c), why pseudonymised and not anonymised.** The study needs age, sex and smoking status for each scan, and it needs to know that P0's two scans belong to one person. Our attack shows those variables alone point to every patient. So the collection can't be made anonymous without losing what the study needs, and that is the justification.

## 9. Regulatory classification

### 9.1 Classification

Our project produces a curated collection, not a model, so we classify that first and then the model the group intends to build from it. We follow the order of `lectures/week12/classify.py`.

**The collection.**
- **Rule 11, is it software with a medical purpose?** No. It is a set of images and a table with no intended medical purpose of its own, and it gives nobody information to diagnose or treat a patient. So it is not a device, and Rule 11 doesn't apply.
- **AI Act.** It isn't an AI system either.

**The radiomics model, MDR Annex VIII Rule 11:**
- **Software with a medical purpose?** Yes.
- **Information used for diagnostic or therapeutic decisions?** Yes, it supports a referral decision.
- **Could those decisions cause death or irreversible deterioration?** No.
- **Serious deterioration or surgical intervention?** No. A miss delays a referral for lung function tests. **Class IIa.**
- If the purpose were lung cancer screening, a miss could mean serious deterioration, and it would be **class IIb**.

**The radiomics model, AI Act Article 6:**
- **Is it a product covered by Annex I legislation?** Yes, the MDR.
- **Must it undergo third-party conformity assessment?** Yes, class IIa needs a notified body. **High-risk under Article 6(1)**, with obligations from 2 August 2028 (the date in the Week 12 lecture).
- Annex III isn't needed for this route.
- While the model stays in the research group and isn't placed on the market, these obligations don't apply yet.

### 9.2 Intended purpose

The model takes one adult chest CT series and gives one number: a score of how strongly the lung texture looks like that of smokers. A radiologist uses it to decide whether to refer the patient for lung function testing. It is not for diagnosing a specific disease, not for lung cancer screening, not for children, and not for use without a radiologist reading the scan. It needs non-contrast CT with HU calibration and slices of 5 mm or less, from a scanner type it was validated on.

### 9.3 Annex IV elements

Using the split in `lectures/week12/annex4.py`.

A script can produce these from our repository:
- **1(c) software versions:** the git history.
- **2(c) computational resources:** a laptop, and the whole pipeline runs in seconds.
- **2(g) validation and test logs:** the 12 leak checks, 9 server checks, 5 FHIR checks, the attack table and the quality checks, all in `outputs/`.

Our scripts produce these in part:
- **2(d) data requirements, provenance, labelling and cleaning:** `purpose.md`, the manifest, the curation log, `profile.csv` and the label in 8.2. What is missing is the labelling. Our smoking status is a stale record, not a label someone checked.
- **2(b) design choices:** `profile.csv`, the inclusion rule and the 2D choice.
- **3 monitoring:** the air check rerun on what the server returns is input monitoring. Somebody would still have to write the plan.

These need a person:
- 1(a) the intended purpose (draft in 9.2)
- 1(b), 1(d), 1(e) and 1(g)
- 2(a) development methods
- 2(e) human oversight
- 2(f) change control
- 6 risk management
- 8 the post-market plan
- 9 the declaration of conformity

2(d) would also have to say plainly that the training data is 3 patients from one scanner, so nothing trained on it could claim to work elsewhere.

## 10. A real data access policy

The policy is EUCAIM's (Cancer Image Europe), from its Data Holders Handbook v1.0, https://eucaim.gitbook.io/handbook, read on 7 December 2026. We first chose The Cancer Imaging Archive, but its site didn't load when we wrote this.

**What it has**, controls that are built into the process:
- **A named committee for joining.** Every data holder applies through an Expression of Interest. The Access Committee has the Technical Board review the anonymisation protocol, risk analysis and quality controls. The Ethical and Legal Board reviews the legal documents, and the Management Board and Steering Committee decide.
- **A named committee for access.** Every data user's request goes through a negotiator and is reviewed by the Access Committee.
- **Signed agreements:** a Data Transfer Agreement for data that moves to a reference node, and a Data Sharing Agreement for data that stays in a federated node.
- **Data that stays at home.** In the federated option the images never leave the hospital. That is the strongest control here, because nobody has to trust the user.

**What it only asserts**, things the data holder declares and nobody measures:
- That "no identifiable information (direct or indirect) is present".
- That anonymisation or pseudonymisation was "adequate", shown by documents.
- That there is "GDPR compliance".

The handbook warns about text burned into images and about faces, and it lists tools for both. But the re-identification risk assessment is optional. Our own collection would pass a header check with zero leaks, and sex plus age still point to every patient. So an optional risk assessment is exactly the control that would have caught our problem.

**What needs somebody's continuous attention:**
- The Access Committee has to judge every new request, for as long as the platform runs.
- Federated nodes have to be kept secure and patched by each hospital.
- The access conditions agreed for each request have to be followed up.
- Outputs need checking every time someone wants to take a result out. We found no rule for this in the handbook, so this control is missing as far as we can tell.

**Compared with our setup.** EUCAIM has the committees and agreements we skipped because our data is synthetic. We have the attack it leaves optional. On real data we would need both.

## References

- DICOM PS3.15, Annex E: Attribute Confidentiality Profiles. https://dicom.nema.org/medical/dicom/current/output/html/part15.html
- Regulation (EU) 2025/327 on the European Health Data Space, Articles 14, 51, 53, 68, 77 and 78. https://eur-lex.europa.eu/eli/reg/2025/327/oj/eng
- Regulation (EU) 2017/745 (MDR), Annex VIII Rule 11.
- Regulation (EU) 2024/1689 (AI Act), Article 6 and Annex IV.
- Regulation (EU) 2016/679 (GDPR), Articles 6, 9 and 89.
- EUCAIM Data Holders Handbook v1.0. https://eucaim.gitbook.io/handbook
- Weiskopf N.G., Weng C. Methods and dimensions of electronic health record data quality assessment. JAMIA 2013;20(1):144-151.
- HY-489 course repository: `labs/lab04`, `labs/lab05`, `lectures/week04`, `lectures/week10`, `lectures/week11/catalogue.py`, `lectures/week12/classify.py` and `annex4.py`.
