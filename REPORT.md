# Track 7 report - An imaging research collection

**Track:** 7 · **Group:** Αλέξανδρος Κυριακίδης (5435), Βλάσης Παπαδόπουλος (5482), Πελοπίδας Ντόλας (5472) · **Date:** 13 December 2026

Every number below is in a file in outputs/. The README says which script writes which file.

## 0. Summary

A radiomics group wants chest CT to compare lung texture in smokers vs non-smokers.
Our question: what does that study need from the Lab 4 archive, and how much re-identification risk comes with keeping it.

What we did: inclusion rule -> 47 of 84 instances kept (3 patients). De-identified them with a profile written row by row from PS3.15 Annex E (keyed pseudonyms, dates shifted per patient). Served them from Orthanc over DICOMweb, indexed them with FHIR and attached age, sex and smoking status through the pseudonym.

What we found: nothing identifying survives (leak scan 0 hits from 202 values, QIDO answers 0 hits). The Lab 5 shape attack finds at most 1 of our 4 studies. But sex + age, which the study needs, point every study to the right patient for anyone with the hospital records. So its pseudonymous, not anonymous.
The quality label is E because every smoking status is 2.8 to 10 years older than the scan.

Main limit: 3 synthetic patients and 1 smoker. Enough to test the pipeline, not to answer the question.

# Part I: the technical work

## 1. The question

What does a lung texture study on adult chest CT need from the images, and how much re-identification risk comes with keeping it?

Who its for: a radiomics research group. They want to compare lung texture between adult smokers and non-smokers.
On every axial slice they take the HU values in the lungs, work out simple numbers (mean, spread) and average them per series.
So they need chest CT with correct HU and pixel sizes, plus age, sex and smoking status for each scan.

Why it matters: the hospital has to decide what to hand over, and everything the study needs is also something an attacker can use. The brief says Lab 5 matched 7 of 10 studies on shape alone, so we wanted to look at both sides at the same time.

Same question as in the plan.

## 2. The data

Files we used:
- labs/lab04/data/archive/ -> 85 files, 84 DICOM (9 patients, 10 studies, 12 series) + the migration notes
- labs/lab01/data/patients.csv -> only LAST, FIRST, BIRTHDATE, GENDER, to find each patient in the cohort
- labs/lab01/data/observations.csv -> only the LOINC 72166-2 rows (smoking status)

Not used: every other cohort column (SSN, address, income, ethnicity etc) and the conditions, medications and encounters. The study doesnt need them.

From the images the rule uses Modality, ImageType and BodyPartExamined. The measurements use RescaleSlope, RescaleIntercept, PixelSpacing, SliceThickness and ImagePositionPatient.
PatientSex stays. The birth date is only used once to get the age, then its removed.

Whats wrong with the data, by the Week 7 dimensions (outputs/manifest.csv, curation_log.md):
- Completeness: S8 has no RescaleIntercept so its pixels arent in HU. S2 and S9 are missing one slice each. S4 (MR) has no PixelSpacing.
- Correctness: one S9 file is cut in the middle of the pixels. A derived copy in S8 reuses the SOPInstanceUID of another slice. The S3 X-ray is stored inverted.
- Concordance: S6 mixes two patients. Two headers disagree with the cohort (one on sex, one on surname). P0 has two spellings of his name. One protocol is written 4 different ways in StudyDescription. S2 says SliceThickness 3 mm but SpacingBetweenSlices 5 mm.
- Plausibility: air in S8 reads +24 HU instead of -1000.
- Currency: the smoking status on record is 2.8 to 10 years older than the scan (outputs/quality_currency.csv). For our only smoker its 10 years.

The currency one hits the question directly. We compare smokers and non-smokers with a label that might not be true anymore.

## 3. Method

The pipeline only goes one way:
curate.py -> deidentify.py -> leak_scan.py -> upload.py -> check_server.py -> fhir_index.py -> clinical.py -> shape_attack.py + quality_label.py

**Curation (src/curate.py)**
What we did: an inclusion rule with 11 conditions checked in order (purpose.md). The first one that fails goes in the manifest as the reason. It only uses coded tags (Modality, ImageType, BodyPartExamined).
Why: the descriptions spell the same protocol 4 ways.
2D vs 3D: we picked 2D. A missing slice in 2D costs one slice, so S2 and S9 stay with a flag. 3D would leave only P0.
Cohort match: exact on surname, first name, birth date and sex.
Other choice: a looser match, but then someone has to check every near match by hand.
Air: mean of four 8x8 corners on every slice. The only repair allowed is putting back a missing RescaleIntercept, and only if air then lands on -1000.

**De-identification (profile.csv, src/deidentify.py)**
Profile: one row per attribute in the kept files, with the Table E.1-1 code, our action, the option that allows it and why.
Allow-list: anything not in the profile gets removed, same for every private tag.
Why: in Lab 5 the table only covered 26 of the 60 attributes in the archive and the rest went out as they were. An allow-list cant do that.
Options: Basic, Clean Pixel Data, Clean Descriptors, Retain Longitudinal Modified Dates, Retain Patient Characteristics.
Pseudonym and UIDs: HMAC-SHA256 with a secret key, so you cant test a guess without the key. The pseudonym also goes in PatientName (Z allows a dummy) so viewers show something.
Dates: one offset per patient, between -365 and +365 days, never 0.
Other choice: remove the dates (then the 49 days between the two P0 scans are lost), or one offset for the whole archive (keeps the hospital calendar).
Age and sex: age in years on the scan day goes in as PatientAge instead of the birth date. Sex stays.
Descriptions -> CT CHEST and CT CHEST AXIAL.
Burned in text: every slice goes through the Lab 5 text detector before anything is written, and the script stops if it finds something.
Other choice: blank regions on CT. That changes the pixels the study measures. The only image with a name drawn in it was a screen capture and curation already dropped it.
Key: secret, link table, UID map and crosswalk go in key/, never in git. Whoever has key/ is the hospital.

**Leak scan (src/leak_scan.py)**
Takes every name, ID, date and UID from all 84 archive files and looks for each one in every attribute of every released file (file meta and sequences too). Also checks private tags, the allow-list, UIDs, the date gap, the counts and air.
Self-test: plants a surname, a date and a private tag in a copy and checks all 3 get found.

**Serving (src/upload.py, src/check_server.py)**
STOW-RS, one request per study. The script refuses any file thats not marked as de-identified, because Orthanc keeps whatever it gets.
The checks only use DICOMweb, like an outsider would: QIDO with includefield=all on every level, QIDO searches with the real identifiers, WADO-RS for every instance.

**FHIR (src/fhir_index.py)**
One Patient per pseudonym (pseudonym, sex and a PSEUDED security label), one ImagingStudy per study, one Endpoint for the DICOMweb address.
Built from the QIDO answers and not from our files, so it describes what is actually served. Validated with fhir.resources (R5).

**Clinical file (src/clinical.py)**
Runs on the hospital side since it needs the key. For each study: age on the scan day, sex, and the last smoking status recorded on or before the scan. No dates, names or cohort IDs.

**Attack (src/shape_attack.py)**
Fingerprint: the Lab 5 one (modalities, number of series, number of instances per study), then the same plus what we keep (sex, age, shifted date).
Attacker: has the hospital archive and knows everything we publish, so they apply our rule to their copy first.
Scoring: a match only counts if its the right one, checked with the UID map in the key.
Changes tried: cut every series to 11 slices, age in 20-year bands.

**Quality label (src/quality_label.py)**
The five dimensions and grades of lectures/week11/catalogue.py, with the checks rewritten for images (section 8.2).

**Course code vs ours**
- Lab 5 code of Αλέξανδρος Κυριακίδης (pseudonym.py, deident.py, pixels.py) -> pseudonyms, UID remap, date shift and the text detector in deidentify.py
- course lab05/src/verify.py -> the idea for the leak search and the shape fingerprint
- Week 4 compose file -> Orthanc, image changed to orthancteam/orthanc (the course one has no ARM build)
- Week 11 catalogue.py -> the grading
- ours: the rule and curation, the allow-list profile, the STOW/QIDO/WADO checks, the FHIR index, the clinical join, the scored attack with its changes, and the label for images

## 4. Results

**Curation** (outputs/manifest.csv, outputs/series.csv)

| | archive | kept | on the server |
|---|---|---|---|
| instances | 84 | 47 | 47 |
| series | 12 | 4 | 4 |
| studies | 10 | 4 | 4 |
| patients | 9 | 3 | 3 |

All 13 defects have a decision. One repair: S8 intercept, air +24.2 HU as stored -> -999.8 HU (outputs/air_check.csv).

**De-identification** (outputs/deid_summary.csv, outputs/deid_actions.csv): 47 instances out, 59 UIDs remapped, 12 intercepts put back, 0 slices with burned in text, 0 private tags, 0 attributes outside the profile.

**Leak scan** (outputs/leak_scan.csv): 12 of 12 pass.
- 202 identifying values (61 text, 29 dates, 112 UIDs), 0 hits
- self-test: the planted surname, date and private tag all found
- the two P0 scans still 49 days apart
- no released study date equals an original one

**Server** (outputs/stow.csv, outputs/qido_check.csv, outputs/qido_counts.csv): 9 of 9 pass.
- 47 sent, 47 stored, 0 failed
- instances per series = manifest: S1 12/12, S2 12/12, S8 12/12, S9 11/11
- 2,143 QIDO values, 0 hits
- searching with the 9 real PatientIDs, 9 surnames, 4 original study UIDs and 4 original dates -> 0 results
- WADO-RS: 47 of 47 back, same pixels, 0 hits in the headers

**Air** (outputs/air_check_release.csv, outputs/air_check_server.csv): -1000.2, -999.7, -999.9, -999.8 HU, same in the release and on the server.

**FHIR** (outputs/fhir_check.csv): 8 resources, 0 validation errors, every reference resolves, 47 instances = manifest.

**Clinical** (outputs/clinical.csv): 1 smoker (P0, 37, two scans), 2 never smokers (women, 41 and 52).

**Lung HU** (outputs/air_check_server.csv): mean -799.9 to -800.1 HU, SD 12.1 to 12.2 in every series. Theyre phantoms, so this only shows the pipeline works, nothing about smoking.

**Shape attack** (outputs/attack.csv, outputs/attack_cost.csv), out of 4 released studies:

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

- Curation already changed the shapes, so the Lab 5 attack gets 0 of 4 against the whole archive.
- If they apply our rule first they get 1 of 4: S9, the only series with 11 slices.
- The shifted dates kill the date attack completely.
- Sex + age point all 4 studies to the right patient. The two P0 scans share his sex and age, the other two patients differ.
- Cutting every series to 11 slices costs 3 of 47 slices (6.4%) and fixes the shape, but on its own does nothing against sex + age. Age bands alone dont help either, S9 still stands out.
- Both together -> 2 of 4. The two women look the same, P0 is the only man.

**Quality label** (outputs/quality_label.csv): E on the worst dimension (currency), C on the mean (section 8.2).

So basically: the images need HU and geometry and those cost little. The study also needs age, sex and smoking status per scan, and with 3 patients those let anyone with the hospital records find everyone.
Coarsening shape and age saves 2 of 4 studies, the man is still found.
The collection is pseudonymous. What protects it is who gets it and under what rules (sections 7 and 10).

## 5. What did not work

**FHIR failed validation the first time**
Orthanc QIDO with includefield=all leaves out StudyDescription at study level, even though we sent it. We passed the empty value into FHIR, FHIR doesnt allow empty strings, 4 of the 8 resources failed.
What we did: ask for the field by its tag (includefield=00081030) and leave out anything that comes back empty.
We only caught it because the index is built from what the server answers.

**The course Orthanc image didnt run**
The Week 4 compose file uses jodogne/orthanc-plugins which has no ARM build, so on our laptop it just exits. Switched to orthancteam/orthanc (same people).

**Our first fix for the attack didnt work**
Cutting to 11 slices killed the shape signal but changed nothing once sex + age were in. Age bands alone didnt help either. Only both together did something, and the man is still found by sex alone.
We tried both but didnt apply them to the release. The study needs sex and 20-year age bands are very coarse for texture, so thats for the research group to decide.

Results we dont trust:
- lung HU is the same in every patient because the phantoms are built that way
- smoking status is 2.8 to 10 years old, so smoker / never smoker might be wrong at scan time
- the leak scan only finds values we already know are identifiers. A name typed by hand in a free text field wouldnt be found if its not on our list
- the text detector only finds text near the brightest value, mid-grey text gets through

What the code cant handle:
- compressed pixel data, we only tested uncompressed
- private tags we might want to keep, all of them get removed
- a patient that isnt an exact cohort match, they get dropped not reviewed

## 6. If the data were real

What breaks: a real archive has what this one doesnt. Vendor private tags, overlays, mid-grey text, names inside nested sequences, compressed pixels, greek names that tools mess up.
The allow-list would still drop unknown attributes, but the text detector and the leak scan would miss things.
An exact cohort match fails on transliteration and typos.
The key being a file on a laptop would be the weakest point.

What changes: with hundreds of patients sex + age alone wouldnt single people out anymore. Then wed measure how many patients share each sex / age band / series shape and set a minimum group size before release.
Chest CT can show body shape and implants, so someone would have to look at the images, not just the headers.
The key would go to a key management service run by someone outside the project, with every use logged.

Before wed trust a result on real patients:
- hundreds of patients, enough smokers and non-smokers in every age and sex group, several scanners with the scanner differences corrected
- smoking status recorded close to the scan, ideally pack-years
- contrast status from a coded field, not guessed from the descriptions
- texture features validated on a test set they werent built on
- ethics approval, a DPIA, a data permit or agreement and a secure place for the group to work (section 7)

# Part II: the data and regulatory package

## 7. Governance

The data is synthetic so none of these controls were actually needed. Each paragraph says what we did and what it would have to be on real data.

### 7.1 The controller

The controller is PAGNI University Hospital, Heraklion. It holds the imaging archive and the cohort and decides what goes in the release and why.
Principal investigator: the head of the radiomics group, played here by Βλάσης Παπαδόπουλος. Once the group has the data its a controller for its own analysis.
Key holder: the hospital data protection office, played here by Αλέξανδρος Κυριακίδης.
On real data the hospital DPO signs off on the release.

### 7.2 The basis

GDPR Article 6(1)(e), the public task of a public hospital, plus Article 9(2)(j) scientific research since its health data.
9(2)(j) needs the Article 89 safeguards, which is what we built: pseudonymisation, minimisation, dates shifted per patient.
Under the EHDS (from 2029) the group would apply for a data permit under Article 68, for scientific research under Article 53(1)(e).
Ethics approval and a DPIA on top. None of this applies to synthetic data.

### 7.3 The access route

The group asks the hospital (later the health data access body) and an agreement names everyone who gets access.
Each person gets their own read-only Orthanc account over DICOMweb, the clinical file is in the same environment, and they work there instead of downloading the images.
What we have: Orthanc on a laptop, one shared login, no TLS.
Real data: TLS, one account per person, no port open to the internet, and an access log someone actually reads (Week 10 showed what happens to a log nobody keeps up with).

### 7.4 The data

The group gets the 47 de-identified images and the clinical file (age, sex, smoking status per scan, nothing else), joined by one pseudonym: HMAC of the hospital PatientID with a secret key.
Key, link table, UID map, crosswalk and cohort link stay with the hospital in key/ and the group never sees them.
Our attack shows sex + age still point every study to the right patient for anyone with the hospital records, so its personal data and we treat it like that.

### 7.5 The outputs

Only aggregate results leave, never images or per-patient rows, and the hospital checks every output before it goes out.
With 1 smoker any result split by group describes one person, so no per-group result can leave. The Week 10 threshold of at least 5 per cell rules it out, and the Week 10 differencing attack shows two approved outputs can still isolate someone.
Real data: every output logged with what it released.

### 7.6 The end

At the end the group deletes its copies and the hospital deletes the release.
Orthanc keeps every file it gets in its storage volume, so deleting the release folder isnt enough, the volume and its backups have to go too. For us thats docker compose down -v.
The key is kept for the retention period and then destroyed. Destroying it doesnt make the data anonymous, sex, age and shape still point to the patients for anyone with the archive.

## 8. Dataset description and quality label

### 8.1 Article 77 description

Article 77(1) wants the source, scope, main characteristics and nature of the data, and the conditions for getting it.
- Source: the imaging archive of PAGNI University Hospital (Lab 4 export) and its cohort (Lab 1). Synthetic, from the course generator, not real patients.
- Scope: adult chest CT. 3 patients aged 37 to 52 (two women, one man), 4 studies, 4 axial series, 47 instances, plus a clinical file with 4 rows.
- Main characteristics: CT at 120 kVp, one scanner model, 128x128 pixels, 0.7 mm pixels, 5 mm slice spacing, in HU (outputs/quality_by_series.csv). Dates shifted per patient. De-identified with PS3.15 Annex E + five options (profile.csv), indexed in FHIR R5.
- Nature: pseudonymised personal health data. The images are "medical imaging studies and related imaging reports", a priority category under Article 14(1)(d), so for secondary use theyre Article 51(1)(a), "electronic health data from EHRs". Smoking status is Article 51(1)(b), "data on factors impacting on health".
- Conditions: a data permit for scientific research, access only to the pseudonymised data inside the hospital environment.

### 8.2 Article 78 quality and utility label

Computed by src/quality_label.py with the five dimensions and grades from catalogue.py (A at 95, B 85, C 70, D 50, E below). Each dimension gets the score of its worst check.

| dimension | worst check | worst | grade | mean | grade |
|---|---|---|---|---|---|
| completeness | slices present against the position grid | 95.92% | A | 98.64% | A |
| correctness | all checks at 100% | 100.00% | A | 100.00% | A |
| concordance | SliceThickness equals SpacingBetweenSlices | 74.47% | C | 92.45% | B |
| plausibility | all checks at 100% | 100.00% | A | 100.00% | A |
| currency | smoking status recorded within 1 year before the scan | 0.00% | E | 8.33% | E |
| **label** | **currency** | **0.00%** | **E** | **79.88%** | **C** |

How each one is computed (all 18 checks are in outputs/quality_checks.csv):
- Completeness: slices present vs the grid from ImagePositionPatient (47 of 49), the attributes the study needs in every instance, age + sex + smoking status for every study.
- Correctness: valid UIDs, CT/CHEST/ORIGINAL, HU units, sex and smoking values from the allowed lists.
- Concordance: SliceThickness vs SpacingBetweenSlices (S2 disagrees on 12 slices), slice gaps vs SpacingBetweenSlices (41 of 43), SliceLocation vs position, image sex/age vs the clinical file.
- Plausibility: air within 50 HU of -1000 and lung between -950 and -600 HU on every slice, pixel spacing 0.3 to 1.5 mm, age 18 to 100.
- Currency: how long before the scan the smoking status was recorded (outputs/quality_currency.csv): 2.8, 6.5, 9.9 and 10.0 years.

Per series completeness: S2 92.3%, S9 91.7%, S1 and S8 100% (outputs/quality_by_series.csv).

Same thing as in Week 11: the A dimensions are the ones the data holder can fix on its own. The E one is about the cohort and only the hospital clinical process can fix it.

Rest of Article 78(3):
- (a) documentation: purpose.md, profile.csv, the manifest and this report. DICOM for the images, FHIR R5 for the index.
- (c) quality management: every file has a recorded decision and every check is a script anyone can rerun. Bias review: just that its 3 people.
- (d) coverage: 3 adults, one hospital, one scanner model. Doesnt represent any population.
- (f) modifications: linked to the cohort through the pseudonym, one repair (the S8 intercept).

### 8.3 The permit paragraph

Purpose: scientific research, Article 53(1)(e), point (ii) "training, testing and evaluation of algorithms", which is what the group wants to do.
Article 68(1)(b), necessary and proportionate: three clinical variables, no birth dates, no real dates, only images that pass the rule.
Article 68(1)(c), why pseudonymised and not anonymised: the study needs age, sex and smoking status per scan, and needs to know the two P0 scans are the same person. Our attack shows those alone point to every patient.
So it cant be made anonymous without losing what the study needs, thats the justification.

## 9. Regulatory classification

### 9.1 Classification

Our project makes a curated collection, not a model, so we classify that first and then the model the group wants to build from it. Same order as lectures/week12/classify.py.

The collection:
Rule 11, software with a medical purpose? No. Its images and a table with no medical purpose of its own, and it doesnt give anyone information to diagnose or treat. Not a device, so Rule 11 doesnt apply. Not an AI system either.

The model, MDR Annex VIII Rule 11:
- medical purpose? yes
- information for diagnostic or therapeutic decisions? yes, a referral decision
- could it cause death or irreversible deterioration? no
- serious deterioration or surgery? no, a miss delays a referral for lung function tests -> class IIa
- if the purpose was lung cancer screening, a miss could mean serious deterioration -> IIb

The model, AI Act Article 6:
- product under Annex I legislation? yes, the MDR
- needs third-party conformity assessment? yes, IIa needs a notified body -> high-risk under Article 6(1), obligations from 2 August 2028 (date from the Week 12 lecture)
- Annex III isnt needed for this route

While it stays in the research group and isnt on the market, none of this applies yet.

### 9.2 Intended purpose

The model takes one adult chest CT series and gives a score of how much the lung texture looks like a smoker.
A radiologist uses it to decide whether to refer the patient for lung function tests.
Its not for diagnosing a specific disease, not for lung cancer screening, not for children, and not without a radiologist reading the scan.
It needs non-contrast CT in HU with slices of 5 mm or less, from a scanner type it was validated on.

### 9.3 Annex IV elements

Using the split from lectures/week12/annex4.py.

A script can produce these from our repo:
- 1(c) software versions: the git history
- 2(c) computational resources: a laptop, the whole pipeline runs in seconds
- 2(g) validation and test logs: 12 leak checks, 9 server checks, 5 FHIR checks, the attack table and the quality checks, all in outputs/

Our scripts produce part of:
- 2(d) data requirements, provenance, labelling, cleaning: purpose.md, manifest, curation log, profile.csv and the label in 8.2. Whats missing is the labelling, our smoking status is an old record and not a checked label
- 2(b) design choices: profile.csv, the inclusion rule, the 2D choice
- 3 monitoring: rerunning the air check on what the server returns is input monitoring, but someone still has to write the plan

Needs a person: 1(a) intended purpose (draft in 9.2), 1(b), 1(d), 1(e), 1(g), 2(a) development methods, 2(e) human oversight, 2(f) change control, 6 risk management, 8 post-market plan, 9 declaration of conformity.

2(d) would also have to say clearly that the training data is 3 patients from one scanner, so nothing trained on it can claim to work anywhere else.

## 10. A real data access policy

Policy: EUCAIM (Cancer Image Europe), Data Holders Handbook v1.0, https://eucaim.gitbook.io/handbook, read 7 December 2026.
We first picked The Cancer Imaging Archive but the site wouldnt load when we wrote this.

What it has (built into the process):
- a named committee for joining: data holders apply with an Expression of Interest. The Access Committee gets the Technical Board to review the anonymisation protocol, risk analysis and quality controls, and the Ethical and Legal Board to review the legal documents. Then the Management Board and Steering Committee decide
- a named committee for access: every data user request goes through a negotiator and gets reviewed by the Access Committee
- signed agreements: a Data Transfer Agreement if the data moves to a reference node, a Data Sharing Agreement if it stays in a federated node
- data that stays home: in the federated option the images never leave the hospital. Strongest control here, nobody has to trust the user

What it only asserts (the data holder says so, nobody measures it):
- that "no identifiable information (direct or indirect) is present"
- that the anonymisation or pseudonymisation was adequate, shown with documents
- "GDPR compliance"

The handbook warns about burned in text and faces and lists tools for both, but the re-identification risk assessment is optional.
Our collection would pass a header check with 0 leaks, and sex + age still find every patient. So the optional check is exactly the one that would have caught our problem.

What needs someone paying attention all the time:
- the Access Committee judging every new request, for as long as the platform runs
- federated nodes kept secure and patched by each hospital
- the access conditions agreed for each request, followed up
- outputs checked every time someone takes a result out. We found no rule for this in the handbook, so as far as we can tell this control is missing

Compared to us: EUCAIM has the committees and agreements we skipped because our data is synthetic, we have the attack it leaves optional. On real data youd need both.

## References

- DICOM PS3.15, Annex E: Attribute Confidentiality Profiles. https://dicom.nema.org/medical/dicom/current/output/html/part15.html
- Regulation (EU) 2025/327 on the European Health Data Space, Articles 14, 51, 53, 68, 77 and 78. https://eur-lex.europa.eu/eli/reg/2025/327/oj/eng
- Regulation (EU) 2017/745 (MDR), Annex VIII Rule 11.
- Regulation (EU) 2024/1689 (AI Act), Article 6 and Annex IV.
- Regulation (EU) 2016/679 (GDPR), Articles 6, 9 and 89.
- EUCAIM Data Holders Handbook v1.0. https://eucaim.gitbook.io/handbook
- Weiskopf N.G., Weng C. Methods and dimensions of electronic health record data quality assessment. JAMIA 2013;20(1):144-151.
- HY-489 course repository: labs/lab04, labs/lab05, lectures/week04, lectures/week10, lectures/week11/catalogue.py, lectures/week12/classify.py and annex4.py.
