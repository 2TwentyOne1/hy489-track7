# Track 7 report - An imaging research collection

**Track:** 7 · **Group:** Αλέξανδρος Κυριακίδης (5435), Βλάσης Παπαδόπουλος (5482), Πελοπίδας Ντόλας (5472) · **Date:** 13 December 2026

Git history: https://github.com/2TwentyOne1/hy489-track7 (private repo, ask us for access)

Every number below is in a file in outputs/, the README says which script makes which file.

## 0. Summary

A radiomics group wants chest CT to compare lung texture in smokers and non-smokers. Our question was what that study needs from the Lab 4 archive, and how much re-identification risk comes with keeping it.

We kept 47 of the 84 instances (3 patients), de-identified them with a profile based on PS3.15 Annex E, put them on Orthanc, made a FHIR index and added age, sex and smoking status through a pseudonym.

Nothing identifying got through the leak scan or the server checks. The Lab 5 shape attack only matches 1 of our 4 studies, but sex and age (which the study needs) are enough to find all 3 patients if you have the hospital records. So the data is pseudonymous, not anonymous. The quality label came out E because the smoking status is 2.8 to 10 years old.

The big limit is that its 3 synthetic patients and only 1 smoker, so it tests the pipeline but cant answer the question.

# Part I: the technical work

## 1. The question

What does a lung texture study on adult chest CT need from the images, and how much re-identification risk comes with keeping it?

The study is for a radiomics group that wants to compare lung texture in adult smokers and non-smokers. They measure HU inside the lungs on each slice and average it per series. So they need chest CT with correct HU and pixel size, and age, sex and smoking status for each scan.

The hospital has to decide what to give them, and everything the study needs can also be used to find people. The brief says Lab 5 matched 7 of 10 studies just from their shape, so we wanted to see how ours does.

The question didnt change from the plan.

## 2. The data

We used the Lab 4 archive (85 files, 84 DICOM, 9 patients, 10 studies, 12 series). From the Lab 1 cohort we only used the name, birth date and sex columns of patients.csv to find each patient, and the smoking status rows (LOINC 72166-2) of observations.csv. Nothing else from the cohort, the study doesnt need it.

From the images we use Modality, ImageType and BodyPartExamined for the rule, and RescaleSlope, RescaleIntercept, PixelSpacing, SliceThickness and ImagePositionPatient for measuring. We keep PatientSex and use the birth date once to get the age.

Problems in the data by the Week 7 dimensions (more in curation_log.md):

Completeness - S8 has no RescaleIntercept, S2 and S9 are each missing a slice, S4 has no PixelSpacing.
Correctness - one S9 file is cut short, a derived copy in S8 reuses another SOPInstanceUID, the S3 X-ray is stored inverted.
Concordance - S6 has two patients in it, two headers dont match the cohort, P0 has two name spellings, the protocol is written 4 ways, and S2 says thickness 3 mm but spacing 5 mm.
Plausibility - air in S8 is +24 HU instead of -1000.
Currency - the smoking status was recorded 2.8 to 10 years before the scan (outputs/quality_currency.csv). For our one smoker its 10 years. Thats a problem for the question itself since we compare smokers and non-smokers.

## 3. Method

Order: curate.py -> deidentify.py -> leak_scan.py -> upload.py -> check_server.py -> fhir_index.py -> clinical.py -> shape_attack.py and quality_label.py

Curation (curate.py)
11 rules checked in order (purpose.md), the first one that fails is the reason in the manifest. Only coded tags are used, not the descriptions, since the same protocol is written 4 ways.
We went with 2D, so S2 and S9 stay in with a flag. With 3D only P0 would be left.
The cohort match is exact (surname, first name, birth date, sex). A looser match would need someone to check each case by hand.
Air is the mean of the 4 corners of every slice. The only fix we allow is putting back a missing RescaleIntercept, if that brings air to -1000.

De-identification (profile.csv, deidentify.py)
One row per attribute with the E.1-1 code, what we do with it and why. Anything not in the profile gets deleted, and so does every private tag. In Lab 5 the table missed 34 of the 60 attributes, so this time we went with an allow-list.
Options: Basic, Clean Pixel Data, Clean Descriptors, Retain Longitudinal Modified Dates, Retain Patient Characteristics.
Pseudonyms and new UIDs are HMAC-SHA256 with a secret key. The pseudonym also goes in PatientName.
Dates move by one random offset per patient (-365 to +365, never 0), so P0 keeps 49 days between scans. Removing dates would lose that, and one offset for everyone would keep the hospital calendar.
The birth date is replaced by PatientAge in years. Sex is kept. Descriptions become CT CHEST and CT CHEST AXIAL.
Every slice goes through the Lab 5 text detector first and the script stops if it finds text. We didnt blank anything because that would change the pixels we measure. The one image with a name in it (a screen capture) was already dropped in curation.
The key files go in key/ which never gets committed.

Leak scan (leak_scan.py)
All names, IDs, dates and UIDs from the 84 archive files, searched in every attribute of every released file including the file meta. Plus checks for private tags, UIDs, the date gap, the counts and air. It also plants 3 fake leaks in a copy to make sure it finds them.

Server (upload.py, check_server.py)
Upload with STOW-RS, which refuses any file not marked as de-identified. After that we only check through DICOMweb: QIDO for every study, series and instance, QIDO searches with the real IDs, names, UIDs and dates, and WADO-RS for every instance.

FHIR (fhir_index.py)
A Patient per pseudonym, an ImagingStudy per study and an Endpoint, built from the QIDO answers and validated with fhir.resources (R5).

Clinical file (clinical.py)
Made on the hospital side with the key. Age, sex and the latest smoking status before the scan, for each study. No dates, names or cohort IDs.

Attack (shape_attack.py)
Same fingerprint as Lab 5 (modalities, series and instances per study), then with what we keep added on (sex, age, date). The attacker has the archive and knows our rule. A match only counts if its correct, which we check with the key. We also tried cutting every series to 11 slices and 20 year age bands.

Quality label (quality_label.py)
The 5 dimensions and grades from the Week 11 catalogue.py, with checks for images (section 8.2).

Reused code: the pseudonym, UID, date shift and text detector parts come from the Lab 5 code of Αλέξανδρος Κυριακίδης. The leak scan and attack ideas come from the course verify.py, Orthanc from the Week 4 compose file (we changed the image for ARM), and the grading from catalogue.py. The rest is ours.

## 4. Results

Curation (manifest.csv, series.csv)

| | archive | kept | on the server |
|---|---|---|---|
| instances | 84 | 47 | 47 |
| series | 12 | 4 | 4 |
| studies | 10 | 4 | 4 |
| patients | 9 | 3 | 3 |

All 13 defects have a decision. The S8 fix took air from +24.2 to -999.8 HU (air_check.csv).

De-identification (deid_summary.csv): 47 instances, 59 new UIDs, 12 intercepts put back, no burned in text, no private tags, nothing outside the profile.

Leak scan (leak_scan.csv): 12 of 12 pass. 0 hits from 202 values (61 text, 29 dates, 112 UIDs), the 3 planted leaks get found, P0 is still 49 days apart and no date matches an original one.

Server (stow.csv, qido_check.csv, qido_counts.csv): 9 of 9 pass. 47 sent and stored, counts match the manifest (S1 12, S2 12, S8 12, S9 11), 0 hits in 2,143 QIDO values, searching with the 9 real IDs, 9 surnames, 4 UIDs and 4 dates finds nothing, and WADO gives back all 47 with the same pixels.

Air on the release and the server: -1000.2, -999.7, -999.9 and -999.8 HU (air_check_release.csv, air_check_server.csv).
FHIR: 8 resources, 0 errors (fhir_check.csv).
Clinical file: 1 smoker (P0, 37, two scans) and 2 never smokers (both women, 41 and 52).
Lung HU is about -800 with SD 12 in every series (air_check_server.csv). Its a phantom so this doesnt say anything about smoking.

Shape attack (attack.csv, attack_cost.csv), out of 4 studies:

| what the attacker uses | re-identified | ambiguous | no match | pointing to the right patient |
|---|---|---|---|---|
| shape (Lab 5), whole archive | 0 | 3 | 1 | 0 |
| shape, after our rule | 1 | 3 | 0 | 1 |
| shape + date | 0 | 0 | 4 | 0 |
| shape + sex + age (what we release) | 2 | 2 | 0 | 4 |
| cut to 11 slices: shape | 0 | 4 | 0 | 0 |
| cut to 11 slices: shape + sex + age | 2 | 2 | 0 | 4 |
| 20 year age bands: shape + sex + band | 2 | 2 | 0 | 4 |
| both: cut + sex + band | 0 | 4 | 0 | 2 |

Against the whole archive the Lab 5 attack gets 0, because curation already changed the shapes. If the attacker applies our rule first they get S9, the only series with 11 slices. The shifted dates stop the date attack.
But with sex and age every study points to the right patient. Cutting all series to 11 slices (3 of 47 slices, 6.4%) or using age bands doesnt help on its own. Both together get it down to 2 of 4, and P0 is still found because hes the only man.

Quality label: E overall because of currency, C on average (quality_label.csv, section 8.2).

So basically the images cost very little, but the variables the study needs are enough to find all 3 patients. The collection is pseudonymous and has to be protected by who gets it and how (sections 7 and 10).

## 5. What did not work

The FHIR index failed validation the first time. Orthanc doesnt return StudyDescription at study level with includefield=all, so we wrote an empty string and FHIR doesnt allow that (4 of 8 resources failed). We fixed it by asking for the tag directly (includefield=00081030) and skipping empty fields. We only noticed because the index is built from what the server sends back.

The Orthanc image from the Week 4 compose file doesnt run on ARM, so it just exits on our laptop. We used orthancteam/orthanc instead.

Our first idea for the attack (cutting to 11 slices) didnt do anything once sex and age were in, and age bands alone didnt either. Together they help a bit but the man is still found. We didnt apply them because the study needs sex and 20 year bands are too rough, thats for the research group to decide.

Things we dont trust: the lung HU (the phantoms are all the same), the smoking status (too old), the leak scan (it only finds values we already know about) and the text detector (it misses grey text).

Things the code cant do: compressed images (not tested), keeping useful private tags (we delete all of them), and patients without an exact cohort match (dropped instead of checked).

## 6. If the data were real

A real archive would have private tags, overlays, grey text, names inside sequences, compressed images and greek names that get mangled. The allow-list would still delete unknown tags, but the leak scan and the text detector would miss stuff. The exact cohort match would fail on typos and transliteration. And the key being a file on a laptop is the weakest part.

With hundreds of patients sex and age wouldnt be unique anymore, so we would count how many patients share each sex, age band and series shape and set a minimum before releasing. Someone would also have to look at the images themselves, not just the headers. The key would have to be held by someone outside the project, with every use logged.

Before believing a result on real data we would need hundreds of patients with enough smokers and non-smokers in each age and sex group, more than one scanner (corrected for), smoking status from around the time of the scan, contrast from a coded field, and texture features tested on data they werent built on. Plus ethics approval, a DPIA, a permit and a safe place to work (section 7).

# Part II: the data and regulatory package

## 7. Governance

The data is synthetic so none of this was really needed. For each part we say what we did and what it would need with real data.

### 7.1 The controller

The controller is PAGNI University Hospital, Heraklion. It has the archive and the cohort and decides what gets released. The principal investigator is the head of the radiomics group (Βλάσης Παπαδόπουλος plays this), and the group becomes a controller for its own analysis once it gets the data. The key is held by the hospital data protection office (Αλέξανδρος Κυριακίδης plays this). With real data the DPO would have to sign off.

### 7.2 The basis

The hospital would use GDPR Article 6(1)(e) (public task) and Article 9(2)(j) (scientific research), since its health data. 9(2)(j) needs the Article 89 safeguards, which is what we did with the pseudonyms, minimisation and the date shift. From 2029 under the EHDS the group would need a data permit (Article 68) for research under Article 53(1)(e). It would also need ethics approval and a DPIA. None of this is needed for synthetic data.

### 7.3 The access route

The group asks the hospital (later the health data access body) and an agreement lists everyone who gets access. Each person gets a read only Orthanc account and uses the data there, the clinical file too, without downloading anything. Right now our Orthanc runs on a laptop with one shared login and no TLS. With real data it would need TLS, personal accounts, no open ports and an access log that someone actually checks.

### 7.4 The data

The group gets the 47 images and the clinical file (age, sex, smoking status), linked by the pseudonym, which is an HMAC of the hospital PatientID with a secret key. The key, link table, UID map and crosswalk stay with the hospital in key/ and the group never sees them. Since sex and age are enough to find each patient with the hospital records, we treat it as personal data.

### 7.5 The outputs

Only aggregate results can leave, no images or per patient rows, and the hospital checks them first. Since theres only 1 smoker, any result split by group is really about one person, so those cant leave at all (Week 10 says at least 5 per cell). Week 10 also showed that two allowed outputs can be subtracted to find one person. With real data every output would be logged.

### 7.6 The end

At the end the group deletes its copies and the hospital deletes the release. Orthanc keeps everything it receives in its volume, so the volume and the backups have to be deleted too (for us docker compose down -v). The key is kept for the retention period and then destroyed. Destroying it doesnt make the data anonymous though, sex, age and shape still point to the patients if you have the archive.

## 8. Dataset description and quality label

### 8.1 Article 77 description

Source: the PAGNI University Hospital imaging archive (Lab 4) and cohort (Lab 1). Synthetic, not real patients.
Scope: adult chest CT, 3 patients aged 37 to 52 (2 women, 1 man), 4 studies, 4 series, 47 instances, and a clinical file with 4 rows.
Main characteristics: CT at 120 kVp from one scanner model, 128x128, 0.7 mm pixels, 5 mm spacing, in HU (quality_by_series.csv). Dates shifted per patient, de-identified with PS3.15 Annex E (profile.csv), indexed in FHIR R5.
Nature: pseudonymised health data. Imaging is a priority category under Article 14(1)(d), so for secondary use its Article 51(1)(a), data from EHRs. Smoking status is Article 51(1)(b), factors affecting health.
Conditions: a data permit for research, with access only inside the hospital.

### 8.2 Article 78 quality and utility label

Made with quality_label.py using the 5 dimensions and grades from catalogue.py (A 95, B 85, C 70, D 50, E below). Each dimension gets the grade of its worst check. All 18 checks are in quality_checks.csv.

| dimension | worst check | worst | grade | mean | grade |
|---|---|---|---|---|---|
| completeness | slices present vs the slice grid | 95.92% | A | 98.64% | A |
| correctness | all at 100% | 100.00% | A | 100.00% | A |
| concordance | SliceThickness = SpacingBetweenSlices | 74.47% | C | 92.45% | B |
| plausibility | all at 100% | 100.00% | A | 100.00% | A |
| currency | smoking status within 1 year of the scan | 0.00% | E | 8.33% | E |
| label | currency | 0.00% | E | 79.88% | C |

Completeness is the slices present vs the slice grid (47 of 49) plus the attributes and clinical values the study needs. Concordance drops because S2 has thickness 3 mm and spacing 5 mm on 12 slices, and 2 of the 43 slice gaps are 10 mm. Currency is how old the smoking record is at the time of the scan: 2.8, 6.5, 9.9 and 10.0 years (quality_currency.csv). Per series completeness is S2 92.3%, S9 91.7% and 100% for the other two (quality_by_series.csv).

Like in Week 11, the things the hospital can fix on its own get A. The E is in the cohort and needs the clinical side to fix it.

The rest of Article 78(3): documentation is purpose.md, profile.csv, the manifest and this report. Quality management is that every decision is recorded and every check can be rerun, the only bias note is that its 3 people. Coverage is 3 adults from one hospital and one scanner. The only modifications are the S8 fix and the link to the cohort.

### 8.3 The permit paragraph

The purpose is scientific research under Article 53(1)(e)(ii), training and testing algorithms. For Article 68(1)(b) we only give 3 clinical variables, no birth dates, no real dates, and only the images that pass the rule. Article 68(1)(c) asks why it cant be anonymous. The study needs age, sex and smoking status per scan and needs to know the two P0 scans are the same person, and our attack shows those alone are enough to find everyone. So it cant be anonymised without losing what the study needs.

## 9. Regulatory classification

### 9.1 Classification

Our project makes a dataset, not a model. The dataset isnt a medical device because it has no medical purpose and doesnt give anyone information to diagnose or treat, so Rule 11 doesnt apply. It isnt an AI system either.

The model the group wants to build from it, going through Rule 11 like classify.py: it has a medical purpose (yes), it gives information for a diagnostic decision (yes, whether to refer the patient), and a wrong answer wouldnt cause death or serious harm, it just delays a referral. So class IIa. If it was used for lung cancer screening it would be IIb.

AI Act Article 6: its a product under the MDR (Annex I) and IIa needs a notified body, so its high-risk under 6(1) from 2 August 2028 (date from the Week 12 lecture). As long as it stays in the research group and isnt sold, this doesnt apply yet.

### 9.2 Intended purpose

The model takes one adult chest CT series and gives a score of how much the lungs look like a smokers lungs. A radiologist uses it to decide if the patient should get lung function tests. It is not for diagnosing a disease, not for cancer screening, not for children and not without a radiologist. It needs non-contrast CT in HU with slices of 5 mm or less, from a scanner it was tested on.

### 9.3 Annex IV elements

Using the split from annex4.py. Our scripts can fully produce 1(c) software versions (the git history), 2(c) resources (a laptop, a few seconds) and 2(g) test logs (all the checks in outputs/).
They partly produce 2(d) data provenance and cleaning (purpose.md, manifest, curation log, profile, label), 2(b) design choices, and 3 monitoring (the air check on the server is input monitoring).
Everything else needs a person: the intended purpose, human oversight, change control, risk management, the post-market plan and the declaration.
2(d) would also need to say the data is only 3 patients from one scanner, so a model trained on it shouldnt be trusted anywhere else.

## 10. A real data access policy

We used the EUCAIM (Cancer Image Europe) Data Holders Handbook v1.0, https://eucaim.gitbook.io/handbook, read 7 December 2026. We wanted to use The Cancer Imaging Archive but the site wouldnt load.

What it has: committees. Data holders apply and the Access Committee gets the Technical Board to check the anonymisation, risk analysis and quality, and the Ethical and Legal Board to check the legal documents, then the Management Board decides. Every data request also goes to the Access Committee. There are signed agreements (a transfer or a sharing agreement), and in the federated option the data never leaves the hospital, which is the strongest part.

What it only asserts: that "no identifiable information (direct or indirect) is present", that the anonymisation was good enough, and GDPR compliance. These are documents the data holder sends, nobody tests them. The re-identification risk check is optional. Our data would pass a header check with 0 leaks and still have every patient findable through sex and age, so the optional check is the one that would actually catch it.

What needs constant attention: the Access Committee reviewing every request, each hospital keeping its node secure, following up the access conditions, and checking outputs. We couldnt find anything about output checking in the handbook, so that looks like its missing.

Compared to us, they have the committees and agreements we skipped and we have the attack they leave optional. Real data would need both.

## References

- DICOM PS3.15, Annex E: Attribute Confidentiality Profiles. https://dicom.nema.org/medical/dicom/current/output/html/part15.html
- Regulation (EU) 2025/327 on the European Health Data Space, Articles 14, 51, 53, 68, 77 and 78. https://eur-lex.europa.eu/eli/reg/2025/327/oj/eng
- Regulation (EU) 2017/745 (MDR), Annex VIII Rule 11.
- Regulation (EU) 2024/1689 (AI Act), Article 6 and Annex IV.
- Regulation (EU) 2016/679 (GDPR), Articles 6, 9 and 89.
- EUCAIM Data Holders Handbook v1.0. https://eucaim.gitbook.io/handbook
- Weiskopf N.G., Weng C. Methods and dimensions of electronic health record data quality assessment. JAMIA 2013;20(1):144-151.
- HY-489 course repository: labs/lab04, labs/lab05, lectures/week04, lectures/week10, lectures/week11/catalogue.py, lectures/week12/classify.py and annex4.py.
