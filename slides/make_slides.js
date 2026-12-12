// Builds slides/slides.pptx, which LibreOffice then exports to slides.pdf.
// Needs pptxgenjs (NODE_PATH) and the pptx skill's apply_theme.js (PPTX_SKILL).
// For small changes it is easier to edit slides/slides.pptx directly and
// export it to PDF again from LibreOffice or PowerPoint.
const pptxgen = require("pptxgenjs");
const path = require("path");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const HERE = __dirname;
const OUT = path.join(HERE, "slides.pptx");

const THEME = {
  name: "HY489 Track 7",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1C2127", lt1: "FFFFFF", dk2: "26333B", lt2: "EEF2F3",
    accent1: "00897B", accent2: "D1802B", accent3: "5B6B75",
    accent4: "B9DCD7", accent5: "F3DDC2", accent6: "9AA5B1",
    hlink: "00897B", folHlink: "5B6B75",
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";          // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "HY-489 Track 7: An imaging research collection";
pres.author = "Αλέξανδρος Κυριακίδης, Βλάσης Παπαδόπουλος, Πελοπίδας Ντόλας";
const C = pres.SchemeColor;
const MONO = "Courier New";

// ---------------------------------------------------------------- layouts
const footer = (color) => ({
  text: { text: "HY-489 Track 7 · An imaging research collection",
          options: { x: 0.6, y: 6.95, w: 7, h: 0.3, fontSize: 10, color, isTextBox: true } },
});

pres.defineSlideMaster({
  title: "TITLE",
  background: { color: THEME.colors.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.9, w: 7.4, h: 1.6,
        fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 3.65, w: 7.4, h: 1.6,
        fontSize: 20, color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: THEME.colors.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.4, w: 9.6, h: 0.9,
        fontSize: 36, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "speaker", type: "body", x: 10.3, y: 0.55, w: 2.43, h: 0.6,
        fontSize: 13, italic: true, color: C.accent3, align: "right", valign: "middle", margin: 0 }, text: "" } },
    footer(C.accent3),
  ],
  slideNumber: { x: 12.13, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: C.accent3, align: "right" },
});

pres.defineSlideMaster({
  title: "STATEMENT",
  background: { color: THEME.colors.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.2, w: 9.5, h: 1.3,
        fontSize: 44, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "speaker", type: "body", x: 10.3, y: 0.3, w: 2.43, h: 0.5,
        fontSize: 13, italic: true, color: C.accent4, align: "right", valign: "middle", margin: 0 }, text: "" } },
    footer(C.accent6),
  ],
  slideNumber: { x: 12.13, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: C.accent6, align: "right" },
});

// ---------------------------------------------------------------- helpers
function circleNum(slide, n, x, y, name) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: 0.55, h: 0.55, fill: { color: C.accent1 },
    line: { color: C.accent1 }, objectName: name });
  slide.addText(String(n), { x, y, w: 0.55, h: 0.55, fontSize: 18, bold: true, color: C.background1,
    align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: name + " number" });
}

function card(slide, x, y, w, h, name, fill) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12,
    fill: { color: fill || C.background2 }, line: { color: fill || C.background2 }, objectName: name });
}

// a dark box with real script output in monospace
function outputCard(slide, x, y, w, h, title, lines, name, size) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12,
    fill: { color: C.text2 }, line: { color: C.text2 }, objectName: name });
  slide.addText(title, { x: x + 0.3, y: y + 0.2, w: w - 0.6, h: 0.35, fontFace: MONO, fontSize: 12,
    color: C.accent4, margin: 0, isTextBox: true, objectName: name + " title" });
  slide.addText(lines.map((l, i) => ({ text: l.text, options: {
      color: l.color || C.background1, breakLine: i < lines.length - 1 } })),
    { x: x + 0.3, y: y + 0.65, w: w - 0.6, h: h - 0.85, fontFace: MONO, fontSize: size || 14,
      valign: "top", margin: 0, paraSpaceAfter: size ? 8 : 5, isTextBox: true, objectName: name + " lines" });
}

const PASS = (t) => ({ text: "pass  " + t });
const FAIL = (t) => ({ text: "FAIL  " + t, color: C.accent5 });

// ---------------------------------------------------------------- 1 title
pres.addSection({ title: "Start" });
let s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Start" });
s.addText("An imaging research collection", { placeholder: "title" });
s.addText([
  { text: "HY-489 Track 7 · chest CT for a lung texture study", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 10 } },
  { text: "Αλέξανδρος Κυριακίδης · Βλάσης Παπαδόπουλος · Πελοπίδας Ντόλας", options: { fontSize: 16 } },
], { placeholder: "body" });
s.addImage({ path: path.join(HERE, "ct_slice.png"), x: 8.73, y: 1.4, w: 4.0, h: 4.0,
  rounding: false, altText: "One released CT slice in the lung window: a synthetic phantom with two lungs and a spine",
  objectName: "CT slice" });
s.addText("One slice from our release, lung window. The data is synthetic.", { x: 8.73, y: 5.5, w: 4.0, h: 0.4,
  fontSize: 11, color: C.accent6, margin: 0, isTextBox: true, objectName: "CT caption" });
s.addNotes("Αλέξανδρος opens. Hi, we are Track 7. A research group wants chest CT scans to study whether smokers' lungs look different. We turned the hospital's messy Lab 4 archive into a collection we could hand over. This picture is one of the slices we actually released.");

// ---------------------------------------------------------------- 2 question
pres.addSection({ title: "The question" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "The question" });
s.addText("The question", { placeholder: "title" });
s.addText("Αλέξανδρος", { placeholder: "speaker" });
s.addText("What does a lung texture study on adult chest CT need from the images, and how much re-identification risk comes with keeping it?",
  { x: 0.6, y: 1.55, w: 12.1, h: 1.2, fontSize: 24, color: C.text1, margin: 0, isTextBox: true, objectName: "question" });
const needs = [
  ["Chest CT with correct HU", "Texture is measured in HU and mm, so calibration and pixel size have to be right."],
  ["Age, sex, smoking status", "For each scan, from the hospital's patient records, joined by a pseudonym."],
  ["The price of keeping them", "How many patients could someone with the hospital's records find again?"],
];
needs.forEach(([head, body], i) => {
  const x = 0.6 + i * 4.15;
  card(s, x, 3.2, 3.8, 2.75, "need " + (i + 1));
  circleNum(s, i + 1, x + 0.35, 3.5, "need circle " + (i + 1));
  s.addText(head, { x: x + 0.35, y: 4.25, w: 3.1, h: 0.5, fontSize: 20, bold: true, color: C.text1,
    margin: 0, isTextBox: true, objectName: "need head " + (i + 1) });
  s.addText(body, { x: x + 0.35, y: 4.8, w: 3.1, h: 1.4, fontSize: 15, color: C.text1, valign: "top",
    margin: 0, isTextBox: true, objectName: "need body " + (i + 1) });
});
s.addNotes("The study compares lung texture between smokers and non-smokers, one slice at a time. So it needs three things. Chest CT where the HU values are right. Age, sex and smoking status for each scan. And our question is the third box: what does keeping those cost in re-identification risk.");

// ---------------------------------------------------------------- 3 pipeline
pres.addSection({ title: "What we found" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "What we found" });
s.addText("From archive to collection", { placeholder: "title" });
s.addText("Αλέξανδρος", { placeholder: "speaker" });
const steps = [
  ["Archive", "84 files\n9 patients\n13 defects"],
  ["Curation", "47 kept\n3 patients\n4 series"],
  ["De-identify", "pseudonyms\ndates shifted\nnew UIDs"],
  ["Orthanc", "STOW-RS in\nQIDO, WADO\nchecks"],
  ["FHIR + clinical", "8 resources\nage, sex,\nsmoking"],
];
steps.forEach(([head, body], i) => {
  const x = 0.6 + i * 2.5;
  card(s, x, 1.75, 2.1, 2.2, "step " + (i + 1), i === 0 ? C.background2 : C.accent4);
  s.addText(head, { x: x + 0.2, y: 1.95, w: 1.7, h: 0.5, fontSize: 18, bold: true, color: C.text1,
    margin: 0, isTextBox: true, objectName: "step head " + (i + 1) });
  s.addText(body, { x: x + 0.2, y: 2.55, w: 1.7, h: 1.6, fontSize: 15, color: C.text1, valign: "top",
    margin: 0, isTextBox: true, objectName: "step body " + (i + 1) });
  if (i < steps.length - 1) {
    s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.15, y: 2.68, w: 0.3, h: 0.35,
      fill: { color: C.accent3 }, line: { color: C.accent3 }, objectName: "arrow " + (i + 1) });
  }
});
card(s, 5.6, 4.45, 7.13, 1.6, "key note", C.accent5);
s.addText([
  { text: "The key stays with the hospital. ", options: { bold: true } },
  { text: "The secret, the link table and the UID map live in key/, never in git and never on the server. Only the key holder can turn a pseudonym back into a patient." },
], { x: 5.9, y: 4.6, w: 6.5, h: 1.3, fontSize: 16, color: C.text1, valign: "middle", margin: 0,
  isTextBox: true, objectName: "key note text" });
s.addText("Every arrow is a script, and every number on these slides is in outputs/.",
  { x: 0.6, y: 4.45, w: 4.6, h: 1.6, fontSize: 16, italic: true, color: C.accent3, valign: "middle",
    margin: 0, isTextBox: true, objectName: "scripts note" });
s.addNotes("This is the whole pipeline. It only goes one way. Curation picks the images, de-identification removes identity, Orthanc serves them, and FHIR plus the clinical file index them. The key that links pseudonyms back to patients never leaves the hospital side.");

// ---------------------------------------------------------------- 4 curation
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "What we found" });
s.addText("Curation: 47 of 84 kept", { placeholder: "title" });
s.addText("Αλέξανδρος", { placeholder: "speaker" });
s.addText("47", { x: 0.6, y: 1.55, w: 2.6, h: 1.3, fontSize: 72, bold: true, color: C.accent1, margin: 0,
  isTextBox: true, objectName: "kept number" });
s.addText("of 84 instances kept: 4 axial chest CT series, 4 studies, 3 patients",
  { x: 0.6, y: 2.85, w: 6.0, h: 0.8, fontSize: 16, color: C.text1, margin: 0, isTextBox: true, objectName: "kept label" });
s.addText("Dropped, with the reason in the manifest", { x: 0.6, y: 3.9, w: 5.4, h: 0.45, fontSize: 18, bold: true,
  color: C.text1, margin: 0, isTextBox: true, objectName: "dropped head" });
s.addText([
  { text: "not CT or not chest: MR, X-ray, ultrasound, abdomen", options: { bullet: true, breakLine: true } },
  { text: "a scout, a written report, a screen capture with a name in it", options: { bullet: true, breakLine: true } },
  { text: "a patient from another hospital, not in our cohort", options: { bullet: true, breakLine: true } },
  { text: "a derived duplicate and a file cut short", options: { bullet: true } },
], { x: 0.6, y: 4.4, w: 5.6, h: 2.0, fontSize: 15, color: C.text1, valign: "top", margin: 0, paraSpaceAfter: 6,
  isTextBox: true, objectName: "dropped list" });
card(s, 6.9, 1.6, 5.8, 4.85, "S8 card");
s.addText("One repair: S8", { x: 7.25, y: 1.85, w: 5.1, h: 0.5, fontSize: 20, bold: true, color: C.text1,
  margin: 0, isTextBox: true, objectName: "S8 head" });
s.addText("S8 had no RescaleIntercept, so air read +24 HU instead of -1000. Every other CT from that scanner uses -1024, so we put it back in the released copy.",
  { x: 7.25, y: 2.4, w: 5.1, h: 1.4, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true, objectName: "S8 body" });
s.addText("+24 HU", { x: 7.25, y: 3.95, w: 2.2, h: 0.9, fontSize: 36, bold: true, color: C.accent2, margin: 0,
  isTextBox: true, objectName: "air before" });
s.addShape(pres.shapes.RIGHT_ARROW, { x: 9.5, y: 4.2, w: 0.5, h: 0.4, fill: { color: C.accent3 },
  line: { color: C.accent3 }, objectName: "air arrow" });
s.addText("-999.8 HU", { x: 10.1, y: 3.95, w: 2.5, h: 0.9, fontSize: 36, bold: true, color: C.accent1, margin: 0,
  isTextBox: true, objectName: "air after" });
s.addText("Air on every kept series, measured again after de-identification and again on what the server sends back: -1000.2 to -999.7 HU.",
  { x: 7.25, y: 5.0, w: 5.1, h: 1.2, fontSize: 14, color: C.accent3, valign: "top", margin: 0, isTextBox: true, objectName: "air note" });
s.addNotes("We wrote an inclusion rule with 11 conditions and ran it on every file. 47 instances survive. Each of the 13 Lab 4 defects has a decision in the curation log. The only repair is S8: no intercept, so air read plus 24. We put minus 1024 back and air is minus 1000 again. We kept checking air all the way to the server.");

// ---------------------------------------------------------------- 5 de-identification
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "What we found" });
s.addText("De-identification: nothing leaks", { placeholder: "title" });
s.addText("Βλάσης", { placeholder: "speaker" });
const rows5 = [
  ["Removed", "names, IDs, birth date, hospital, station, accession number, times"],
  ["Pseudonym", "HMAC-SHA256 of the PatientID. The key stays with the hospital"],
  ["Shifted", "dates move by one offset per patient. P0's two scans stay 49 days apart"],
  ["Kept", "sex, age in years, and everything that turns pixels into HU and mm"],
];
rows5.forEach(([head, body], i) => {
  const y = 1.65 + i * 1.18;
  circleNum(s, i + 1, 0.6, y + 0.05, "deid circle " + (i + 1));
  s.addText(head, { x: 1.35, y, w: 4.6, h: 0.4, fontSize: 18, bold: true, color: C.text1, margin: 0,
    isTextBox: true, objectName: "deid head " + (i + 1) });
  s.addText(body, { x: 1.35, y: y + 0.4, w: 4.7, h: 0.7, fontSize: 14, color: C.text1, valign: "top", margin: 0,
    isTextBox: true, objectName: "deid body " + (i + 1) });
});
outputCard(s, 6.5, 1.6, 6.23, 3.6, "$ python src/leak_scan.py", [
  PASS("self-test: 3 planted leaks found"),
  PASS("202 identifying values: 0 hits"),
  PASS("private tags: 0"),
  PASS("attributes outside profile: 0"),
  PASS("gap between studies: 49 -> 49 days"),
  PASS("no date equals an original"),
  PASS("air: -1000.2 ... -999.7 HU"),
  { text: "... 12 of 12 checks pass", color: C.accent4 },
], "leak output");
s.addText("The self-test plants a surname, a date and a private tag in a copy. All three are caught.",
  { x: 6.5, y: 5.45, w: 6.23, h: 0.75, fontSize: 15, italic: true, color: C.accent3, margin: 0, isTextBox: true, objectName: "leak note" });
s.addNotes("The profile has one row per attribute, starting from PS3.15 Annex E. Anything not in the profile is removed. The pseudonym is a keyed hash, so you can't brute-force it without the key. Dates move per patient, so intervals survive. The leak scan takes 202 identifying values from the original archive and looks for every one of them in every released file. Zero hits. And we planted leaks to check the scan actually finds them.");

// ---------------------------------------------------------------- 6 serving
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "What we found" });
s.addText("Serving: what the server gives back", { placeholder: "title" });
s.addText("Πελοπίδας", { placeholder: "speaker" });
outputCard(s, 0.6, 1.6, 6.6, 4.85, "$ python src/check_server.py", [
  PASS("studies 4/4, series 4/4"),
  PASS("instances per series = manifest"),
  PASS("2,143 QIDO values: 0 hits"),
  PASS("search by real ID, surname,"),
  { text: "      UID or date: 0 results" },
  PASS("47/47 pulled back with WADO-RS"),
  PASS("pixels identical to what we sent"),
  PASS("air on served pixels: -1000 HU"),
], "server output", 16);
const stats6 = [
  ["47 / 47", "files stored with STOW-RS, none failed"],
  ["8", "FHIR resources: 3 Patient, 4 ImagingStudy, 1 Endpoint. All valid"],
  ["4 rows", "clinical file: pseudonym, study, age, sex, smoking. 1 smoker, 2 never smoked"],
];
stats6.forEach(([big, small], i) => {
  const y = 1.6 + i * 1.65;
  card(s, 7.6, y, 5.13, 1.45, "server stat " + (i + 1));
  s.addText(big, { x: 7.9, y: y + 0.15, w: 1.9, h: 1.15, fontSize: 30, bold: true, color: C.accent1, valign: "middle",
    margin: 0, isTextBox: true, objectName: "server stat big " + (i + 1) });
  s.addText(small, { x: 9.85, y: y + 0.15, w: 2.65, h: 1.15, fontSize: 14, color: C.text1, valign: "middle",
    margin: 0, isTextBox: true, objectName: "server stat small " + (i + 1) });
});
s.addNotes("We upload only from the release folder, and the script refuses any file not marked de-identified. Then we check the server only through DICOMweb, the way an outsider would. QIDO counts match the manifest, nothing identifying comes back, and searching for a real patient finds nothing. WADO gives back identical pixels. The FHIR index is built from what the server answers. The clinical file is made on the hospital side, because it needs the key.");

// ---------------------------------------------------------------- 7 attack
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "What we found" });
s.addText("The shape attack, rerun on our release", { placeholder: "title" });
s.addText("Βλάσης", { placeholder: "speaker" });
const labels = ["Shape only (Lab 5 attack)", "Shape, after our inclusion rule", "Shape + study date",
  "Shape + sex + age, as released", "11-slice cut + 20-year age bands"];
s.addChart(pres.charts.BAR, [
  { name: "Studies re-identified", labels, values: [0, 1, 0, 2, 0] },
  { name: "Studies that point to the right patient", labels, values: [0, 1, 0, 4, 2] },
], {
  x: 0.6, y: 1.5, w: 8.0, h: 5.0, barDir: "bar", barGrouping: "clustered", barGapWidthPct: 60,
  catAxisOrientation: "maxMin", valAxisMinVal: 0, valAxisMaxVal: 4, valAxisMajorUnit: 1,
  chartColors: [THEME.colors.accent1, THEME.colors.accent2],
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 13, dataLabelColor: THEME.colors.dk1,
  dataLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 14, catAxisLabelColor: THEME.colors.dk1, catAxisLabelFontFace: "+mn-lt",
  valAxisLabelFontSize: 12, valAxisLabelColor: THEME.colors.accent3, valAxisLabelFontFace: "+mn-lt",
  valGridLine: { color: "DDE3E6", size: 1 }, catGridLine: { style: "none" },
  showLegend: true, legendPos: "b", legendFontSize: 13, legendFontFace: "+mn-lt", legendColor: THEME.colors.dk1,
  showTitle: true, title: "Out of 4 released studies", titleFontSize: 14, titleColor: THEME.colors.accent3,
  titleFontFace: "+mn-lt",
  objectName: "attack chart", altText: "Bar chart of the shape attack scenarios",
});
card(s, 9.0, 1.6, 3.73, 4.85, "attack takeaway");
s.addText([
  { text: "Shape alone finds at most 1 of 4.", options: { bold: true, breakLine: true } },
  { text: "Curation already changed the shapes. Lab 5 found 7 of 10.", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Sex and age find everyone.", options: { bold: true, color: C.accent2, breakLine: true } },
  { text: "With 3 patients they are enough. The study needs both.", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Both changes together: 2 of 4.", options: { bold: true, breakLine: true } },
  { text: "The two women look alike. The one man is still found." },
], { x: 9.3, y: 1.85, w: 3.13, h: 4.4, fontSize: 16, color: C.text1, valign: "top", margin: 0, paraSpaceAfter: 6,
  isTextBox: true, objectName: "attack takeaway text" });
s.addNotes("The attacker holds the hospital's archive and tries to match each released study. On shape alone, the Lab 5 attack gets 0 of our 4, because curation already changed the shapes. If they apply our published rule first, they get S9, the only series with 11 slices. Dates don't help them because ours are shifted. But add the sex and age we keep, and all 4 studies point to the right patient. Cutting slices and banding age together saves 2 of 4. The one man is still found.");

// ---------------------------------------------------------------- 8 answer
s = pres.addSlide({ masterName: "STATEMENT", sectionTitle: "What we found" });
s.addText("Pseudonymous, not anonymous", { placeholder: "title" });
s.addText("Βλάσης", { placeholder: "speaker" });
const ans = [
  ["The images", "need HU, pixel size and slice position. Keeping those costs little."],
  ["The variables", "age, sex and smoking status are what the study is about. With 3 patients they find everyone."],
  ["So", "what protects this collection is who gets it and under what rules, not the data itself. That is R1 and R4."],
];
ans.forEach(([head, body], i) => {
  const x = 0.6 + i * 4.15;
  s.addText(head, { x, y: 3.2, w: 3.8, h: 0.6, fontSize: 24, bold: true, color: C.accent4, margin: 0,
    isTextBox: true, objectName: "answer head " + (i + 1) });
  s.addText(body, { x, y: 3.9, w: 3.8, h: 2.6, fontSize: 20, color: C.background1, valign: "top", margin: 0,
    isTextBox: true, objectName: "answer body " + (i + 1) });
});
s.addNotes("So the answer to our question: the images themselves cost little. The clinical variables are the risk, and the study can't do without them. You can't call this collection anonymous. It is pseudonymous, and the protection has to come from governance.");

// ---------------------------------------------------------------- 9 did not work
pres.addSection({ title: "What did not work" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "What did not work" });
s.addText("What didn't work: FHIR failed validation", { placeholder: "title" });
s.addText("Πελοπίδας", { placeholder: "speaker" });
s.addText("What happened", { x: 0.6, y: 1.55, w: 5.9, h: 0.5, fontSize: 20, bold: true, color: C.text1, margin: 0,
  isTextBox: true, objectName: "before head" });
s.addText("Orthanc's QIDO with includefield=all leaves StudyDescription out at study level. We passed the empty value into FHIR, and FHIR allows no empty strings.",
  { x: 0.6, y: 2.1, w: 5.9, h: 1.5, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true, objectName: "before body" });
outputCard(s, 0.6, 3.8, 5.9, 2.65, "$ python src/fhir_index.py", [
  FAIL("every resource validates"),
  { text: "      8 resources, 4 errors" },
  { text: "      description: string should" },
  { text: "      match pattern" },
], "before output");
s.addText("What we did", { x: 6.83, y: 1.55, w: 5.9, h: 0.5, fontSize: 20, bold: true, color: C.text1, margin: 0,
  isTextBox: true, objectName: "after head" });
s.addText("We ask for the field by its tag (includefield=00081030) and leave out anything that comes back empty. The index is built from what the server answers, so this is where we found it.",
  { x: 6.83, y: 2.1, w: 5.9, h: 1.5, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true, objectName: "after body" });
outputCard(s, 6.83, 3.8, 5.9, 2.65, "$ python src/fhir_index.py", [
  PASS("every resource validates"),
  { text: "      8 resources, 0 errors" },
  PASS("every reference resolves"),
  PASS("47 instances = manifest"),
], "after output");
s.addNotes("One thing that didn't work. The first time we built the FHIR index, half the resources failed validation. The server didn't return the study description, even though we sent it, and an empty string isn't valid FHIR. We now ask for that field by tag. The lesson: the server doesn't always give back everything you sent, which is why we build the index from what it answers and check it.");

// ---------------------------------------------------------------- 10 regulatory
pres.addSection({ title: "Regulatory decision" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Regulatory decision" });
s.addText("Hardest decision: what class is the model?", { placeholder: "title" });
s.addText("Πελοπίδας", { placeholder: "speaker" });
s.addText("The collection is not a device. The model built from it is, and either class needs a notified body, so under AI Act Art. 6(1) it is high-risk from 2 August 2028.",
  { x: 0.6, y: 1.5, w: 12.1, h: 0.8, fontSize: 16, color: C.text1, margin: 0, isTextBox: true, objectName: "rule intro" });
const q = [
  ["Medical purpose?", "Yes. It looks at a patient's lungs to support a diagnosis."],
  ["Information for diagnostic decisions?", "Yes. So at least class IIa."],
  ["Could a wrong answer cause serious deterioration?", "Depends on one word of the intended purpose."],
];
q.forEach(([head, body], i) => {
  const x = 0.6 + i * 4.15;
  card(s, x, 2.5, 3.8, 2.0, "rule step " + (i + 1));
  circleNum(s, i + 1, x + 0.3, 2.75, "rule circle " + (i + 1));
  s.addText(head, { x: x + 1.0, y: 2.7, w: 2.6, h: 0.75, fontSize: 15, bold: true, color: C.text1, valign: "middle",
    margin: 0, isTextBox: true, objectName: "rule head " + (i + 1) });
  s.addText(body, { x: x + 0.3, y: 3.55, w: 3.25, h: 0.85, fontSize: 14, color: C.text1, valign: "top",
    margin: 0, isTextBox: true, objectName: "rule body " + (i + 1) });
});
card(s, 0.6, 4.8, 5.9, 1.65, "IIa card", C.accent4);
s.addText([
  { text: "\"refer for lung function tests\"", options: { bold: true, breakLine: true } },
  { text: "A miss delays a referral: class IIa" },
], { x: 0.9, y: 4.95, w: 5.3, h: 1.35, fontSize: 18, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "IIa text" });
card(s, 6.83, 4.8, 5.9, 1.65, "IIb card", C.accent5);
s.addText([
  { text: "\"screen for lung cancer\"", options: { bold: true, breakLine: true } },
  { text: "A miss can mean serious deterioration: class IIb" },
], { x: 7.13, y: 4.95, w: 5.3, h: 1.35, fontSize: 18, color: C.text1, valign: "middle", margin: 0, isTextBox: true, objectName: "IIb text" });
s.addNotes("The hardest decision was R3. The collection itself is just data, not a device. But the model the group will build is. It gives information for a diagnostic decision, so it's at least IIa. Whether it's IIa or IIb depends on one word of its intended purpose: referral for lung tests, or cancer screening. We chose IIa. Either way it needs a notified body, so under AI Act Article 6(1) it is high-risk, from 2 August 2028.");

// ---------------------------------------------------------------- 11 limits + questions
pres.addSection({ title: "End" });
s = pres.addSlide({ masterName: "STATEMENT", sectionTitle: "End" });
s.addText("Limits, and questions", { placeholder: "title" });
s.addText("All three", { placeholder: "speaker" });
s.addText([
  { text: "3 patients and 1 smoker can't answer the study question. They test the pipeline.", options: { bullet: true, breakLine: true } },
  { text: "Phantoms from one scanner: lung HU is -800 for everyone.", options: { bullet: true, breakLine: true } },
  { text: "The leak scan only finds identifiers we already know about.", options: { bullet: true, breakLine: true } },
  { text: "The burned-in text check only finds bright text.", options: { bullet: true } },
], { x: 0.6, y: 3.0, w: 8.2, h: 3.2, fontSize: 20, color: C.background1, valign: "top", margin: 0, paraSpaceAfter: 10,
  isTextBox: true, objectName: "limits list" });
s.addText("Thank you", { x: 9.3, y: 3.0, w: 3.43, h: 1.0, fontSize: 32, bold: true, color: C.accent4, margin: 0,
  isTextBox: true, objectName: "thanks" });
s.addText("Code, outputs and report: our repository, from a fresh clone in under ten minutes.",
  { x: 9.3, y: 4.1, w: 3.43, h: 1.8, fontSize: 16, color: C.background1, valign: "top", margin: 0, isTextBox: true, objectName: "repo note" });
s.addNotes("Our limits, honestly. The sample is tiny and synthetic. The leak scan only finds what we know to look for, and the text detector only finds bright text. Thank you, happy to take questions.");

// ---------------------------------------------------------------- write
pres.writeFile({ fileName: OUT }).then(async () => {
  await applyTheme(OUT, THEME);
  console.log("wrote " + OUT);
});
