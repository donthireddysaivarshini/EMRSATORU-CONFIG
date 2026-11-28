/**
 * Nov 2026 form changes (scripts/apply_ayan_changes_xml.py on Varshini's
 * standardized forms):
 *  - every form opens in CHT (the standardize scripts had left \'image\' in
 *    the upload rules, which stopped 11 forms from rendering at all)
 *  - "Are you uploading an Image or PDF?" opens only the chosen upload
 *  - VSMS / DST: a 0.5 answer ("can do it if given the opportunity") worth half
 *  - VSMS item 27 is "Plays with other children"
 *  - child scales ask the child's date of birth again (age in months)
 */
const fs = require('fs');
const { expect } = require('chai');
const { newHarness, repeat, fill, formsDir } = require('./helpers');

const harness = newHarness();
const ALL_FORMS = fs.readdirSync(formsDir).filter(f => f.endsWith('.xml')).map(f => f.slice(0, -4));
const UPLOAD_FORMS = ALL_FORMS.filter(f =>
  fs.readFileSync(`${formsDir}/${f}.xml`, 'utf8').includes('nodeset="/data/g_supporting_docs/upload_format"'));
// sections that only open after an earlier answer
const OPEN_FIRST = { moca: [['/data/g_patient/conducted_for', 'patient'], ['/data/g_consent/consent_reconfirmed', 'yes']] };

// old-style answers (acknowledged, assessment date, dob, show all, items); the
// helper adds the patient details / Start / End questions
const child = ({ assessmentDate = '2025-12-31', dob = '2024-01-01', items }) =>
  ['yes', assessmentDate, dob, 'no'].concat(items);

describe('Nov 2026 form changes', () => {
  before(async () => harness.start());
  after(async () => harness.stop());

  describe('every form opens', () => {
    for (const form of ALL_FORMS) {
      it(`${form}`, async () => {
        const errors = [];
        const onError = m => m.type() === 'error' && /Error rendering form|FormLogicError/.test(m.text()) && errors.push(m.text());
        harness.page.on('console', onError);
        await harness.clear();
        await harness.loadForm(form);
        harness.page.off('console', onError);
        expect(errors).to.deep.equal([]);
        expect(await harness.page.$('form.or')).to.not.equal(null);
      });
    }
  });

  describe('Are you uploading an Image or PDF?', () => {
    const uploadsAfter = async (form, choice) => {
      await harness.clear();
      await harness.loadForm(form);
      return harness.page.evaluate(async (choice, first) => {
        const q = n => document.querySelector(`[name="/data/g_supporting_docs/${n}"]`).closest('.question');
        const pick = async (name, value) => {
          const radio = document.querySelector(`input[name="${name}"][value="${value}"]`);
          radio.checked = true;
          radio.dispatchEvent(new Event('change', { bubbles: true }));
          await new Promise(r => setTimeout(r, 50));
        };
        for (const [n, v] of first || []) {
          await pick(n, v);
        }
        if (choice) {
          await pick('/data/g_supporting_docs/upload_format', choice);
        }
        const open = n => !q(n).classList.contains('disabled');
        return {
          question: q('upload_format').textContent.replace(/\s+/g, ' ').trim(),
          image: open('upload_scale_image'),
          pdf: open('upload_scale_pdf'),
        };
      }, choice, OPEN_FIRST[form]);
    };

    it('is on every scale with an upload section', () => {
      expect(UPLOAD_FORMS).to.include.members(['ad8', 'cog5', 'ddst', 'dst', 'easi', 'gds15', 'moca',
        'moca_assessment', 'mse', 'phq9', 'vineland', 'vineland_v2', 'vsms']);
    });

    for (const form of UPLOAD_FORMS) {
      it(`${form}: nothing opens until a choice is made, then only that upload`, async () => {
        const none = await uploadsAfter(form, null);
        expect(none.question).to.contain('Are you uploading an Image or PDF?');
        expect([none.image, none.pdf]).to.deep.equal([false, false]);
        const pdf = await uploadsAfter(form, 'pdf');
        expect([pdf.image, pdf.pdf]).to.deep.equal([false, true]);
        const img = await uploadsAfter(form, 'image');
        expect([img.image, img.pdf]).to.deep.equal([true, false]);
      });
    }
  });

  describe('VSMS 0.5 answer', () => {
    for (const form of ['vsms', 'vineland_v2']) {
      it(`${form}: two 0.5 answers earn half the band multiplier each`, async () => {
        // 23.98 months: bands 0-1y and 1-2y (17 items each, multiplier 0.7)
        const items = repeat('yes', 34);
        items[0] = 'half';
        items[1] = 'half';
        const { errors, fields: f } = await fill(harness, form, child({ items }));
        expect(errors, JSON.stringify(errors)).to.be.empty;
        expect(f.band_1_yes_count).to.equal('15');
        expect(f.band_1_half_count).to.equal('2');
        expect(f.total_half_items).to.equal('2');
        expect(f.item_1_score).to.equal('0.35');
        expect(f.band_1_score).to.equal('11.2');           // (15 + 1) x 0.7
        expect(f.raw_score).to.equal('33');                // 32 yes + 2 x 0.5
        expect(f.social_age_months).to.equal('23.1');      // 11.2 + 17 x 0.7
        expect(f.score_status).to.equal('complete');
      });

      it(`${form}: all Yes scores exactly as before`, async () => {
        const { errors, fields: f } = await fill(harness, form, child({ items: repeat('yes', 34) }));
        expect(errors, JSON.stringify(errors)).to.be.empty;
        expect(f.total_half_items).to.equal('0');
        expect(f.raw_score).to.equal('34');
        expect(f.social_age_months).to.equal('23.8');
      });

      it(`${form}: item 27 is "Plays with other children" and offers the 0.5 answer`, async () => {
        await harness.clear();
        await harness.loadForm(form);
        const q = await harness.page.evaluate(() =>
          document.querySelector('[name="/data/g_y1_2/item_27"]').closest('.question').textContent.replace(/\s+/g, ' '));
        expect(q).to.contain('27. Plays with other children');
        expect(q).not.to.contain('own hands');
        expect(q).to.contain('0.5 - Can do it if given the opportunity');
      });
    }
  });

  describe('DST 0.5 answer', () => {
    it('two 0.5 answers in the 18-24 month band earn half of 1.5 months each: DA 22.5, DQ 94', async () => {
      const items = repeat('pass', 29);
      items[25] = 'half';
      items[26] = 'half';
      const { errors, fields: f } = await fill(harness, 'dst', child({ items }));
      expect(errors, JSON.stringify(errors)).to.be.empty;
      expect(f.total_half_items).to.equal('2');
      expect(f.total_passed_items).to.equal('27');
      expect(f.developmental_age_months).to.equal('22.5');
      expect(f.developmental_quotient_rounded).to.equal('94');
      expect(f.score_status).to.equal('complete');
    });

    it('all Pass scores exactly as before: DA 24, DQ 100', async () => {
      const { fields: f } = await fill(harness, 'dst', child({ items: repeat('pass', 29) }));
      expect(f.total_half_items).to.equal('0');
      expect(f.developmental_age_months).to.equal('24');
      expect(f.developmental_quotient_rounded).to.equal('100');
    });
  });

  describe('child date of birth', () => {
    for (const [form, group] of [['dst', 'g_child'], ['vsms', 'g_child'], ['vineland', 'g_child'],
      ['vineland_v2', 'g_child'], ['ddst', 'g_meta']]) {
      it(`${form}: asks the child's date of birth and it is required`, async () => {
        await harness.clear();
        await harness.loadForm(form);
        const q = await harness.page.evaluate(n => {
          const el = document.querySelector(`[name="${n}"]`);
          const box = el && el.closest('.question');
          return box && { shown: !box.classList.contains('disabled'), required: !!box.querySelector('.required') };
        }, `/data/${group}/child_dob`);
        expect(q).to.deep.equal({ shown: true, required: true });
      });
    }
  });
});
