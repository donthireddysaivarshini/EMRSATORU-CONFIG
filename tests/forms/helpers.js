const path = require('path');
const Harness = require('cht-conf-test-harness');

const repo = path.join(__dirname, '..', '..');
// the forms panel points this at an uploaded form before publishing it
const formsDir = process.env.FORMS_DIR || path.join(repo, 'forms', 'app');

const newHarness = () => new Harness({
  directory: __dirname,
  appXFormFolderPath: formsDir,
  // form tests need no app settings (tasks/targets are not tested here)
  appSettingsPath: path.join(__dirname, 'app_settings.json'),
  headless: true,
  args: process.env.CHROMIUM_NO_SANDBOX ? ['--no-sandbox'] : [],
});

const repeat = (value, n) => Array(n).fill(value);

// Nov 2026 standardized scales start with "Patient details & consent" and a
// Start button, and end with an End button. The scoring tests below were
// written for the scale questions only, so this wraps their answers:
//   adult / child scales: conducted for, name, CR, consent, date, age, staff, Start
//   MoCA forms:           conducted for, name, CR, age, Start
// and closes with End (child scales also pass the optional clinical notes).
const PATIENT = 'patient';
const patientStart = date => [PATIENT, 'Test Patient', 'CR1', 'yes', date, '5', 'Tester', 'start'];
const mocaStart = () => [PATIENT, 'Test Patient', 'CR1', '70', 'start'];
const CHILD = ['dst', 'vsms', 'vineland', 'vineland_v2'];
const MOCA = ['moca', 'moca_assessment', 'moca_b', 'moca_telugu'];

const withStandardQuestions = (form, a) => {
  if (CHILD.includes(form)) {
    // old: acknowledged, assessment date, date of birth, show all, items...
    const [ack, date, dob, showAll, ...rest] = a;
    return [...patientStart(date), ack, dob, showAll, ...rest, '', 'end'];
  }
  if (form === 'ddst') {
    // old: test date, date of birth, show all, items...
    const [date, dob, showAll, ...rest] = a;
    return [...patientStart(date), dob, showAll, ...rest, '', 'end'];
  }
  if (form === 'moca_assessment') {
    // old answers end with the assessor's name and, optionally, the date/time;
    // then the paper-sheet photo list (0 added) and End
    const tail = a[a.length - 1] === 'Tester' ? ['2026-11-01 10:00'] : [];
    return [...mocaStart(), ...a, ...tail, 0, 'end'];
  }
  if (MOCA.includes(form)) {
    // a short answer list (no consent) stops at the assessor's name
    const tail = a[a.length - 1] === 'Tester' ? ['2026-11-13 09:30', '09:30'] : [];
    return [...mocaStart(), ...a, ...tail, 'end'];
  }
  return a;
};

// fill a form (all questions are on one page) and return the saved fields;
// `raw: true` passes the answers exactly as given
const fill = async (harness, form, answers, { raw = false } = {}) => {
  await harness.clear();
  const result = await harness.fillForm(form, raw ? answers : withStandardQuestions(form, answers));
  return { errors: result.errors, fields: result.report && result.report.fields };
};

// value of a question right after the form opens (before anything is filled in)
const valueOnOpen = async (harness, form, name) => {
  await harness.clear();
  await harness.loadForm(form);
  return harness.page.evaluate(n => document.querySelector(`[name="${n}"]`)?.value, name);
};

const today = () => new Date().toLocaleDateString('en-CA');

module.exports = { newHarness, repeat, fill, formsDir, valueOnOpen, today, patientStart, withStandardQuestions };

// DDST-II items in form order, with the age (months) from which each is shown
const ddstItems = () => {
  const fs = require('fs');
  const xml = fs.readFileSync(path.join(formsDir, 'ddst.xml'), 'utf8');
  const cutoffs = {};
  for (const m of xml.matchAll(/<bind nodeset="\/data\/g_[a-z]+\/([a-z]+_\d+)"[^>]*ca_months_dec {2}&gt;= ([0-9.]+)"/g)) {
    cutoffs[m[1]] = Number(m[2]);
  }
  const body = xml.slice(xml.indexOf('<h:body'));
  return [...body.matchAll(/<select1 ref="\/data\/g_[a-z]+\/([a-z]+_\d+)"/g)]
    .map(m => ({ name: m[1], domain: m[1].split('_')[0], cutoff: cutoffs[m[1]] }));
};

module.exports.ddstItems = ddstItems;
