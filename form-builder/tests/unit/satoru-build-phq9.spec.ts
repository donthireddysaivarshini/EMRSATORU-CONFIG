// Satoru evaluation: rebuild PHQ-9's score with the new scoring feature
// (points per answer + Add score), exactly as a staff member would in the UI.
// Runs only when SATORU_PHQ9_IN / SATORU_PHQ9_OUT are set.
import { readFileSync, writeFileSync } from 'node:fs'
import { expect, it } from 'vitest'

import { locateNode, flatten } from '@/core/model/ops'
import { normalizeDefaultContent } from '@/core/model/translations'
import { addScore, setPointsForChoice } from '@/core/scoring'
import { readXlsForm, writeXlsForm } from '@/core/xlsform'

const IN = process.env.SATORU_PHQ9_IN
const OUT = process.env.SATORU_PHQ9_OUT

it.skipIf(IN === undefined || OUT === undefined)('rebuilds the PHQ-9 score with points + Add score', async () => {
  const bytes = readFileSync(IN as string)
  const { document: doc } = await readXlsForm(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer)
  expect(doc).not.toBeNull()
  if (doc === null) return
  normalizeDefaultContent(doc)
  doc.settings.formId = 'phq9_ff'

  // 1. Points per answer: "Not at all" 0 … "Nearly every day" 3; the three
  //    "Not completed" answers get no points.
  doc.choiceLists.phq_freq.choices.forEach((c, i) => {
    if (['0', '1', '2', '3'].includes(c.name)) setPointsForChoice(doc, 'phq_freq', i, Number(c.name))
  })

  // 2. Add score right after question 9, tick q1–q9, PHQ-9 cut-offs.
  const q9 = flatten(doc.children).find((n) => n.name === 'phq9_q9')
  const at = q9 === undefined ? null : locateNode(doc, q9.id)
  expect(at).not.toBeNull()
  addScore(doc, at?.parent?.id ?? null, (at?.index ?? 0) + 1, {
    title: 'PHQ-9 total (Form Forge)',
    items: Array.from({ length: 9 }, (_, i) => `phq9_q${i + 1}`),
    bands: [
      { min: 0, label: 'Minimal' },
      { min: 5, label: 'Mild' },
      { min: 10, label: 'Moderate' },
      { min: 15, label: 'Moderately severe' },
      { min: 20, label: 'Severe' },
    ],
  })

  writeFileSync(OUT as string, await writeXlsForm(doc))
})
