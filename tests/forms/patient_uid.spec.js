/**
 * NIMS Patient Unique ID (scripts/add_patient_unique_id.py): made at
 * registration from name, place of birth, mother's name and year of birth,
 * then shown and saved by every NIMS scale form.
 */
const path = require('path');
const { expect } = require('chai');
const Harness = require('cht-conf-test-harness');

const repo = path.join(__dirname, '..', '..');
const harness = new Harness({
  directory: __dirname,
  appXFormFolderPath: path.join(repo, 'forms', 'app'),
  contactXFormFolderPath: path.join(repo, 'forms', 'contact'),
  appSettingsPath: path.join(__dirname, 'app_settings.json'),
  headless: true,
  args: process.env.CHROMIUM_NO_SANDBOX ? ['--no-sandbox'] : [],
});

const SCALES = ['cog5', 'mse', 'phq9', 'ad8', 'easi', 'gds15'];

// one page: date, ward, hospital, name, CR, aadhaar, age, year of birth,
// place of birth, mother's name, sex, then optional fields left blank
const register = ({ name = 'Kamala Devi', age = '70', year = '1956', place = 'Hyderabad', mother = 'Lakshmi' } = {}) =>
  harness.fillContactCreateForm('participant',
    ['2026-11-22', 'W1', 'NIMS', name, 'CR1', '1234', age, year, place, mother, 'female']);

describe('NIMS Patient Unique ID', () => {
  before(async () => harness.start());
  after(async () => harness.stop());
  beforeEach(async () => harness.clear());

  describe('registration', () => {
    it('is 3 letters each of name, place of birth and mother\'s name, then the year of birth', async () => {
      const result = await register();
      expect(result.errors).to.deep.equal([]);
      expect(result.contacts[0].patient_unique_id).to.equal('KAMHYDLAK1956');
      expect(result.contacts[0]).to.include({ year_of_birth: '1956', place_of_birth: 'Hyderabad', mother_name: 'Lakshmi' });
    });

    it('skips spaces and punctuation, capitalises, and pads short parts with X', async () => {
      const result = await register({ name: 'k. ramesh', place: 'Ap', mother: ' sita ', year: '1956' });
      expect(result.errors).to.deep.equal([]);
      expect(result.contacts[0].patient_unique_id).to.equal('KRAAPXSIT1956');
    });

    it('does not save helper fields on the participant', async () => {
      const result = await register();
      expect(result.contacts[0]).to.not.have.any.keys('uid_name', 'uid_birthplace', 'uid_mother');
    });

    it('rejects a year of birth that does not match the age', async () => {
      const result = await register({ age: '70', year: '1990' });
      expect(result.errors.map(e => e.type)).to.include('validation');
    });

    it('accepts a year one off the age (birthday not reached yet)', async () => {
      const result = await register({ age: '70', year: '1955' });
      expect(result.errors).to.deep.equal([]);
      expect(result.contacts[0].patient_unique_id).to.equal('KAMHYDLAK1955');
    });

    it('requires place of birth and mother\'s name', async () => {
      const result = await register({ place: '', mother: '' });
      expect(result.errors.filter(e => e.type === 'validation')).to.have.length(2);
    });
  });

  describe('NIMS scale forms', () => {
    const participant = (extra = {}) => ({
      _id: 'p_uid', type: 'contact', contact_type: 'participant', name: 'Kamala Devi',
      patient_id: 'CR1', age: '70', gender: 'female', parent: { _id: 'camp_1' }, ...extra,
    });

    const noteState = async (form, doc) => {
      harness.pushMockedDoc(doc);
      await harness.loadForm(form, { subject: 'p_uid' });
      return harness.page.evaluate(() => {
        const shown = n => {
          const el = document.querySelector(`[name="/data/g_participant/${n}"]`);
          const q = el && el.closest('.question');
          return q ? (q.classList.contains('disabled') ? null : q.textContent.replace(/\s+/g, ' ').trim()) : 'missing';
        };
        return { id: shown('display_patient_unique_id'), missing: shown('missing_patient_unique_id') };
      });
    };

    for (const form of SCALES) {
      it(`${form}: shows the participant's ID`, async () => {
        const state = await noteState(form, participant({ patient_unique_id: 'KAMHYDLAK1956' }));
        expect(state.id).to.contain('KAMHYDLAK1956');
        expect(state.missing).to.equal(null);
      });
    }

    it('saves the ID in the report', async () => {
      harness.pushMockedDoc(participant({ patient_unique_id: 'KAMHYDLAK1956' }));
      const all0 = Array(9).fill('0');
      const result = await harness.fillForm({ form: 'phq9', subject: 'p_uid' },
        ['yes', 'Kamala Devi', '2026-11-22', '1956-01-01', ...all0, 'completed']);
      expect(result.errors).to.deep.equal([]);
      expect(result.report.fields.patient_unique_id).to.equal('KAMHYDLAK1956');
    });

    it('asks to complete the registration when a participant has no ID yet', async () => {
      const state = await noteState('phq9', participant());
      expect(state.id).to.equal(null);
      expect(state.missing).to.contain('not set yet');
    });
  });
});
