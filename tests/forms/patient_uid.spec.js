/**
 * NIMS Patient Unique ID: made at registration (Varshini's
 * participant-create / participant-edit, scripts/build_participant_forms.py),
 * then shown and saved by every NIMS scale form
 * (scripts/apply_ayan_changes_xml.py).
 */
const fs = require('fs');
const path = require('path');
const { expect } = require('chai');
const { newHarness, patientStart } = require('./helpers');

const harness = newHarness();
const contactDir = path.join(__dirname, '..', '..', 'forms', 'contact');
const SCALES = ['cog5', 'mse', 'phq9', 'ad8', 'easi', 'gds15'];

describe('NIMS Patient Unique ID', () => {
  describe('registration forms', () => {
    for (const form of ['participant-create', 'participant-edit']) {
      const xml = fs.readFileSync(path.join(contactDir, `${form}.xml`), 'utf8');

      it(`${form}: saves patient_unique_id on the participant from name, place of birth, mother's name and year`, () => {
        const bind = xml.match(/<bind nodeset="\/data\/participant\/patient_unique_id"[^>]*calculate="([^"]*)"/);
        expect(bind, 'patient_unique_id calculate').to.not.equal(null);
        for (const part of ['uid_name', 'uid_birthplace', 'uid_mother', 'uid_year']) {
          expect(bind[1]).to.contain(part);
        }
      });

      it(`${form}: the helper fields are not saved on the participant`, () => {
        for (const part of ['uid_name', 'uid_birthplace', 'uid_mother', 'uid_year']) {
          expect(xml).not.to.match(new RegExp(`nodeset="/data/participant/${part}"`));
        }
      });
    }
  });

  describe('NIMS scale forms', () => {
    before(async () => harness.start());
    after(async () => harness.stop());
    beforeEach(async () => harness.clear());

    const participant = (extra = {}) => ({
      _id: 'p_uid', type: 'contact', contact_type: 'participant', name: 'Kamala Devi',
      patient_id: 'CR1', cr_no: 'CR1', age: '70', gender: 'female', parent: { _id: 'camp_1' }, ...extra,
    });

    const noteState = async (form, doc) => {
      harness.pushMockedDoc(doc);
      await harness.loadForm(form, { subject: 'p_uid' });
      return harness.page.evaluate(() => {
        const shown = n => {
          const el = document.querySelector(`[name="/data/g_patient/${n}"]`);
          const q = el && el.closest('.question');
          return q ? (q.classList.contains('disabled') ? null : q.textContent.replace(/\s+/g, ' ').trim()) : 'missing';
        };
        return { id: shown('display_patient_unique_id'), missing: shown('missing_patient_unique_id') };
      });
    };

    for (const form of SCALES) {
      it(`${form}: shows the participant's ID under the patient details`, async () => {
        const state = await noteState(form, participant({ patient_unique_id: 'KAMHYDLAK1956' }));
        expect(state.id).to.contain('KAMHYDLAK1956');
        expect(state.missing).to.equal(null);
      });
    }

    it('PHQ-9 saves the ID in the report and keeps the participant\'s name and CR pre-filled', async () => {
      harness.pushMockedDoc(participant({ patient_unique_id: 'KAMHYDLAK1956' }));
      const answers = [...patientStart('2026-11-22')];
      answers[1] = 'Kamala Devi';   // the pre-filled name, kept
      answers[2] = 'CR1';
      const result = await harness.fillForm({ form: 'phq9', subject: 'p_uid' },
        [...answers, ...Array(9).fill('0'), 'completed', 'end']);
      expect(result.errors).to.deep.equal([]);
      expect(result.report.fields.patient_unique_id).to.equal('KAMHYDLAK1956');
      expect(result.report.fields.nims_uid).to.equal('KAMHYDLAK1956');
    });

    it('name and CR come pre-filled from the participant', async () => {
      harness.pushMockedDoc(participant({ patient_unique_id: 'KAMHYDLAK1956' }));
      await harness.loadForm('phq9', { subject: 'p_uid' });
      // the boxes appear once "conducted for: Patient" is chosen
      await harness.page.evaluate(() => {
        const r = document.querySelector('input[name="/data/g_patient/conducted_for"][value="patient"]');
        r.checked = true;
        r.dispatchEvent(new Event('change', { bubbles: true }));
      });
      await new Promise(r => setTimeout(r, 200));
      const v = await harness.page.evaluate(() => ({
        name: document.querySelector('[name="/data/g_patient/patient_name_confirm"]').value,
        cr: document.querySelector('[name="/data/g_patient/patient_cr_confirm"]').value,
      }));
      expect(v).to.deep.equal({ name: 'Kamala Devi', cr: 'CR1' });
    });

    it('asks to complete the registration when a participant has no ID yet', async () => {
      const state = await noteState('phq9', participant());
      expect(state.id).to.equal(null);
      expect(state.missing).to.contain('not set yet');
    });
  });
});
