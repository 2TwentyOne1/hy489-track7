# Report - Track 7: An imaging research collection

Team: Αλέξανδρος Κυριακίδης, Βλάσης Παπαδόπουλος, Πελοπίδας Ντόλας

Draft. We wrote it before `project/REPORT_TEMPLATE.md` was in the course repo. When the template is out, we move these sections into it.

Every number here comes from a table in `outputs/`. The README says which script makes each one.

## 1. The question

What does a lung texture study on adult chest CT need from the images, and how much re-identification risk comes with keeping it?

The study compares lung texture on chest CT between smokers and non-smokers. It measures HU values inside the lungs, slice by slice (2D), and averages them per series. So it needs chest CT with correct HU values and pixel sizes. For each scan it also needs the patient's age, sex and smoking status.

## 2. Design

The work runs in one direction: archive, curation, de-identification, server, FHIR index, clinical file. Nothing goes back.

- **Curation.** An inclusion rule with 11 conditions, checked in order. The first one that fails is the reason a file is dropped. The rule uses coded tags (Modality, ImageType, BodyPartExamined), never the free-text descriptions.
- **De-identification.** A profile with one row per attribute (`profile.csv`). It starts from PS3.15 Annex E and claims five options: Basic, Clean Pixel Data, Clean Descriptors, Retain Longitudinal Modified Dates and Retain Patient Characteristics. Anything not in the profile is removed, so the profile is a list of what we allow.
- **Pseudonyms and UIDs.** Both come from an HMAC-SHA256 with a secret key. The same patient always gets the same pseudonym, and the same UID always gets the same new UID. Dates move by one offset per patient, between -365 and +365 days and never 0.
- **The key.** `key/` holds the secret, the link table, the UID map, the crosswalk and the cohort link. It never goes into git. Whoever holds it plays the hospital.
- **Serving.** Orthanc with DICOMweb. Only files from `release/` are uploaded, and the upload script refuses any file that isn't marked de-identified.
- **FHIR.** The index is built from what the server answers, not from what we meant to send.

## 3. What we did

**Curation.** We kept 47 of the 84 instances: 4 series in 4 studies from 3 patients. Each of the 13 Lab 4 defects has a decision in `curation_log.md`. The one repair is S8, which had no RescaleIntercept, so air read +24 HU. We put -1024 back in the released copy, and air reads -999.8 afterwards. Two series are each missing one slice (S2 and S9). We keep them with a flag because the analysis is 2D.

**De-identification.** `src/deidentify.py` is built from Αλέξανδρος Κυριακίδης's own Lab 5 code.
- Names, IDs, birth date, accession number, the referring doctor, institution, station, study ID and times are removed or emptied.
- Descriptions become CT CHEST and CT CHEST AXIAL.
- Sex is kept. Age in years on the scan day is added as PatientAge, worked out before the birth date goes.
- 59 UIDs are remapped: 47 SOP, 4 study, 4 series and 4 frame of reference.
- Every slice is checked for burned-in text with the Lab 5 detector before anything is written. None of the 47 has any. The one image with a name drawn into it (S7) was dropped at curation.

**Leak scan.** `src/leak_scan.py` collects 202 identifying values from all 84 archive files: 61 names and IDs, 29 dates and 112 UIDs. It looks for each one in every attribute of every released file, file meta and sequences included. To make sure the scan works, we planted a name, a date and a private tag in a test copy, and it found all three.

**Serving.** `src/upload.py` sends the 47 files with STOW-RS, one request per study. `src/check_server.py` then checks the server using only DICOMweb. QIDO counts every study and series against the manifest, searches every returned value for identifying data, and tries to find patients by their real ID, surname, UID and study date. WADO-RS pulls all 47 instances back, compares the pixels with what we sent, and measures air again.

**FHIR.** `src/fhir_index.py` writes one Patient per pseudonym, one ImagingStudy per study and one Endpoint for the DICOMweb address (FHIR R5). The Patient carries the pseudonym, the sex and a `PSEUDED` security label, and nothing else. All 8 resources validate with `fhir.resources`, the package Lab 2 used.

**Clinical file.** `src/clinical.py` runs on the hospital's side, because it needs the key. It finds each patient in the Lab 1 cohort by surname, first name, birth date and sex. It takes age on the scan day and the last smoking status (LOINC 72166-2) recorded on or before the scan. The output has six columns: pseudonym, study UID, age, sex, smoking status and group. It has no dates, names or cohort IDs.

## 4. Results

| | archive | kept | on the server |
|---|---|---|---|
| instances | 84 | 47 | 47 |
| series | 12 | 4 | 4 |
| studies | 10 | 4 | 4 |
| patients | 9 | 3 | 3 |

- **Leak scan of the release:** 11 of 11 checks pass, with 0 hits from 202 identifying values. There are no private tags and no attributes outside the profile. P0's two scans are still 49 days apart, and no released date equals an original one.
- **QIDO:** 2,143 returned values with 0 identifying hits. Searching by the 9 real PatientIDs, 9 surnames, 4 original study UIDs and 4 original dates returns nothing.
- **WADO-RS:** 47 of 47 instances retrieved, with identical pixels and 0 identifying values in the headers.
- **Air:** -1000.2, -999.7, -999.9 and -999.8 HU, the same in the archive (after the S8 fix), in the release and on the server.
- **Clinical file:** 1 smoker (P0, two scans) and 2 never-smokers.
- **Lung HU:** mean -800 HU and SD 12 HU in every series. The images are synthetic phantoms, so this shows the pipeline works and says nothing about smoking.

**The shape attack.** The attacker holds the hospital's archive and tries to tell which released study is which. A study counts as re-identified when exactly one archive study matches it and that match is the right one. We assume the attacker knows everything we publish, so they apply our inclusion rule to their own copy first.

| what the attacker compares | re-identified | ambiguous | no match | patient found |
|---|---|---|---|---|
| shape (Lab 5), against the whole archive | 0 | 3 | 1 | 0 |
| shape, after applying our rule | 1 | 3 | 0 | 1 |
| shape + study date | 0 | 0 | 4 | 0 |
| shape + sex + age | 2 | 2 | 0 | 4 |
| every series cut to 11 slices: shape | 0 | 4 | 0 | 0 |
| cut to 11 slices: shape + sex + age | 2 | 2 | 0 | 4 |
| age in 20-year bands: shape + sex + band | 2 | 2 | 0 | 4 |
| both changes: cut + sex + 20-year band | 0 | 4 | 0 | 2 |

The table covers all 4 released studies.

Lab 5 matched 7 of 10 studies on shape alone. Our collection starts at 0 of 4, because curation already changed the shapes. An attacker who applies our rule gets 1 of 4: S9, the only series with 11 slices. Cutting every series to 11 slices brings that to 0. The cost is 3 of 47 slices (6%), which matters little in a 2D study.

The cut alone doesn't help once sex and age are added. Together they point to the right patient for all 4 studies, because P0's two scans share the same age and sex and the other two patients differ. Age in 20-year bands alone doesn't help either, because S9 still stands out by its 11 slices.

Both changes together bring it down to 0 studies re-identified, with 2 of 4 still pointing to their patient. The two women become indistinguishable from each other. P0 is the only man, so sex alone still finds him. The cost is 3 slices plus an age known only within 20 years, which is a coarse adjustment for a texture study. That's the best we got without dropping sex, and the study needs sex.

**Answer to our question.** The images need the HU and geometry attributes. The study needs age, sex and smoking status per scan. Keeping them as they are lets anyone who holds the hospital's records re-identify all 3 patients. Coarsening both the shape and the age saves 2 of the 4 studies, and the one man is still found. The collection is pseudonymous, not anonymous. What protects it is who gets it and under what rules (R1, R4), not the data itself.

## 5. Limits

- 3 patients and 1 smoker can't answer the study question. They are enough to test the pipeline.
- The images are phantoms, all from one scanner model at 120 kVp. The lung values are identical across patients.
- The leak scan only finds values we already know are identifiers. Something we didn't think of would not be found.
- The burned-in text detector finds bright text bands. It would miss text drawn in mid-grey.
- The cohort link is an exact match. Real data would need a person to check near matches.
- Smoking status is the last one recorded before the scan, which may be years old.
- We tried the 11-slice cut and 20-year age bands but did not apply them to the release. They help only together, and the one man is still found. Whether to apply them is a decision for the group and the research team.

## 6. One thing that did not work

The FHIR ImagingStudy files failed validation the first time. Orthanc's QIDO answer with `includefield=all` leaves out StudyDescription at study level. We passed the empty string into FHIR, and FHIR doesn't allow empty strings. We now ask for the field by tag (`includefield=00081030`) and leave out any field that comes back empty. It's a small case of the server not returning everything we sent, which is why the index is built from QIDO and checked.

## 7. The data and regulatory package

### R1 Governance

We write it as the Five Safes from Week 10, plus an end paragraph.

**Project.** A radiomics research group wants to compare lung texture on chest CT between adult smokers and non-smokers. The controller is PAGNI University Hospital, Heraklion, which holds the imaging archive and the cohort. The principal investigator is the head of the radiomics group, played in this project by Βλάσης Παπαδόπουλος. The data is synthetic. On real data this would need ethics approval and a data protection impact assessment before any file is prepared.

**People.** Only the radiomics group, named in the agreement, gets access, each person with their own account. On the hospital side, only the person holding the key (Αλέξανδρος Κυριακίδης in this project) can link a pseudonym to a patient. With synthetic data we skipped training and signed confidentiality statements. On real data both would be needed.

**Setting.** The images are served from Orthanc over DICOMweb on the hospital's side. Here it runs on a laptop with one shared login and no TLS. On real data it would need TLS, one account per user, an access log someone actually reads, and no port open to the internet. The research group should work inside the hospital's environment rather than download the files.

**Data.** The group gets two things joined by one pseudonym: the 47 de-identified images, and the clinical file with age, sex and smoking status for each scan. The pseudonym is an HMAC of the hospital's PatientID with a secret key. The hospital holds the key, the link table, the UID map, the crosswalk and the cohort link, kept away from the release (`key/`, never in git). The research group never sees the key. Our own attack shows that sex and age still point to every patient for anyone with the hospital's records. So this is personal data under GDPR, and we treat it as such.

**Outputs.** Only aggregate texture results leave, never images or per-patient rows. With 1 smoker, any result split by group describes that one person, so results by group can't be published from this collection. Week 10's threshold of at least 5 per cell rules them out.

**End.** At the end of the project the group deletes its copies, and the hospital deletes the release and the key. Orthanc keeps every file it receives in its storage volume (`orthanc-db`), so deleting the release folder isn't enough. The server's storage has to be wiped too (`docker compose down -v`), along with any backups. Deleting the key doesn't make the data anonymous, because sex, age and shape still point to the patients for anyone who has the archive.

### R2 Description and label

**Dataset description (Article 77).** Article 77(1) asks for the source, scope, main characteristics and nature of the data, and the conditions for making it available.
- **Source:** the imaging archive of PAGNI University Hospital, the Lab 4 export. Synthetic data made by the course's generator, not real patients.
- **Scope:** adult chest CT. 3 patients, 4 studies, 4 axial series, 47 instances, plus a clinical file with 4 rows.
- **Main characteristics:** CT, 128 × 128 pixels, 0.7 mm pixel spacing, 3 to 5 mm slices, calibrated in HU. Dates shifted per patient. De-identified with PS3.15 Annex E and five options.
- **Nature:** pseudonymised personal health data. Imaging studies are a priority category of EHR data under Article 14(1)(d) ("medical imaging studies and related imaging reports"), so for secondary use they fall under Article 51(1)(a), "electronic health data from EHRs". Smoking status is behavioural, so it falls under Article 51(1)(b), "data on factors impacting on health".
- **Conditions:** a data permit for scientific research. Access is to pseudonymised data inside the hospital's environment.

**Quality and utility label (Article 78).** The brief asks for completeness and plausibility per series. Our curation decisions are that label.

| series | slices | completeness | plausibility |
|---|---|---|---|
| S1 | 12 of 12 | complete | air -999.9 HU, spacing 5 mm throughout |
| S2 | 12, one gap of 10 mm | one slice missing | air -1000.2 HU. SliceThickness says 3 mm and SpacingBetweenSlices says 5 mm. We use ImagePositionPatient |
| S8 | 12 of 12 | complete, derived duplicate dropped | air +24 HU as stored, -999.8 HU after putting RescaleIntercept back |
| S9 | 11 of 12 | one file cut short, dropped | air -999.7 HU |

The rest of Article 78(3), in short:
- (a) **Documentation:** `purpose.md`, `profile.csv` and the manifest. DICOM for the images, FHIR R5 for the index.
- (c) **Quality management:** every file has a recorded decision, and every check is a script that can be rerun. We have no bias review beyond saying the sample is 3 people.
- (d) **Coverage:** 3 adults aged 37 to 52, two women and one man, from one hospital and one scanner model. It doesn't represent any population.
- (f) **Modifications:** linked to the Lab 1 cohort through the pseudonym. One repair (the S8 intercept).

**Permit paragraph (Article 53).** The purpose is scientific research under Article 53(1)(e), and point (ii) covers training, testing and evaluating algorithms. The research group's plan to build a radiomics model fits there. Article 68(1)(b) asks for data that is necessary and proportionate. We release three clinical variables and no exact dates, birth dates or descriptions. Article 68(1)(c) asks why pseudonymised data is needed instead of anonymised data. The study needs age, sex and smoking status for each scan, and it needs to know that two scans belong to the same person. Our attack shows those variables alone point to every patient. So the collection can't be made anonymous without losing what the study needs, and that is the justification.

### R3 Classification

**The collection.** It is not a medical device. It is a set of images and a table with no intended medical purpose of its own. It doesn't give anyone information to diagnose or treat a patient. MDR Rule 11 doesn't apply, and it isn't an AI system under the AI Act.

**The radiomics model.** Its likely intended purpose: "from a chest CT, estimate whether the lungs show smoking-related texture changes, to help a radiologist decide whether to refer the patient for lung function testing."
- **MDR Rule 11.** It is software with a medical purpose. It gives information used to make a diagnostic decision, so it is at least class IIa. A wrong answer would delay a referral, which isn't death or serious deterioration on its own, so we stop at IIa. If the purpose grew to lung cancer screening, a miss could lead to serious deterioration and the class would become IIb.
- **AI Act Article 6(1).** It is part of a product covered by the MDR (Annex I), and class IIa needs a notified body. So it is high-risk, with obligations from 2 August 2028 (the date given in the Week 12 lecture).
- **While it stays in the research group and isn't placed on the market,** these obligations don't apply yet. The classification is about what it would be if it were.

**Annex IV elements.** Our work can feed only part of the technical documentation:
- **2(d) data requirements, provenance and cleaning:** from our purpose, manifest, curation log, profile and quality label.
- **2(g) testing:** only partly. The air check and the lung HU table show the calibration of the inputs, not how well the model performs.

The rest need a person:
- 1(a) the intended purpose
- 2(e) human oversight
- 6 risk management
- 8 the post-market monitoring plan

We would also have to state in 2(d) that the training data is 3 patients from one scanner. No model trained on it could claim to work anywhere else.

### R4 A real policy: EUCAIM

We first picked The Cancer Imaging Archive, but its site wasn't reachable when we wrote this, so we appraise EUCAIM (Cancer Image Europe) instead. Source: the EUCAIM Data Holders Handbook v1.0, https://eucaim.gitbook.io/handbook, read 7 December 2026.

What the policy does:
- **Data holders apply to join.** The Access Committee coordinates two reviews. The Technical Board checks the anonymisation protocol, the risk analysis and the quality controls. The Ethical and Legal Board checks the legal documents. The Management Board and Steering Committee make the final decision.
- **Data holders send documents.** A signed Data Transfer Agreement (when data moves to a reference node) or a Data Sharing Agreement (when it stays in their own federated node). Ethics approval where it applies, a report from their DPO, a DPIA where it applies, and evidence of adequate anonymisation or pseudonymisation.
- **De-identification.** The data holder "must ensure that no identifiable information (direct or indirect) is present". The handbook points out embedded text and face images, and lists tools to remove both. A re-identification risk assessment is optional.
- **Data users request access through a negotiator.** The Access Committee reviews each request. Federated data holders take part in agreeing the access conditions.

Our appraisal against Week 10's Five Safes:
- **Projects and people:** strong. Every dataset and every request goes past a named committee.
- **Settings:** strong when data stays in a federated node, because it never leaves the hospital.
- **Data:** the weak point. The policy asks for no direct or indirect identifiers, but checking for them is optional. Our collection would have passed a header check with zero leaks, and sex plus age still point to all 3 patients. A required risk assessment, like our shape attack, would catch this. A checklist wouldn't.
- **Outputs:** the handbook says nothing on checking what users take out. We couldn't find an output checking rule.

Compared with our setup, EUCAIM has the committees and agreements we skipped because the data is synthetic. We have the attack it leaves optional. On real data we would need both.

*To check against the slides:* the six paragraph headings in R1 (Week 10, slide 7.2) and Week 10's ranking of controls for R4. Neither is in the course repo, so we used the Five Safes from `lectures/week10/request.py`.
