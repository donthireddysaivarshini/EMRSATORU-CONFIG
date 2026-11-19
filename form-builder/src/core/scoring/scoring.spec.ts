import { describe, expect, it } from 'vitest'

import { createNode, newDocument } from '../model/factory'
import { findNode, insertNode } from '../model/ops'
import type { FormDocument, QuestionNode } from '../model/types'
import {
  addScore,
  applyScores,
  bandExpression,
  choicePoints,
  isScoreNode,
  itemExpression,
  maxScore,
  readScoreSpec,
  renameScore,
  setPointsForChoice,
  writeScoreSpec,
} from './index'

/** PHQ-9-shaped list: 0..3 points, plus a "refused" answer worth nothing. */
const withFrequencyList = (doc: FormDocument): void => {
  doc.choiceLists.freq = {
    name: 'freq',
    choices: [
      { name: 'not_at_all', label: { default: 'Not at all' } },
      { name: 'several', label: { default: 'Several days' } },
      { name: 'half', label: { default: 'More than half the days' } },
      { name: 'nearly', label: { default: 'Nearly every day' } },
      { name: 'refused', label: { default: 'Refused' } },
    ],
  }
  ;[0, 1, 2, 3].forEach((p, i) => setPointsForChoice(doc, 'freq', i, p))
}

const addSelect = (doc: FormDocument, name: string, type = 'select_one', listRef = 'freq'): QuestionNode => {
  const q = createNode(doc, type, { listRef }) as QuestionNode
  q.name = name
  insertNode(doc, q, null)
  return q
}

const scoreNode = (doc: FormDocument, id: string): QuestionNode => findNode(doc, id) as QuestionNode

describe('choice points', () => {
  it('stores points in the XLSForm points column and registers the column', () => {
    const doc = newDocument('T')
    withFrequencyList(doc)
    expect(doc.choiceLists.freq.choices[2].extras?.points).toBe('2')
    expect(doc.choiceLists.freq.extraColumnOrder).toContain('points')
    expect(choicePoints(doc.choiceLists.freq.choices[4])).toBeUndefined()
  })

  it('clearing points removes the extra', () => {
    const doc = newDocument('T')
    withFrequencyList(doc)
    setPointsForChoice(doc, 'freq', 1, undefined)
    expect(doc.choiceLists.freq.choices[1].extras).toBeUndefined()
  })
})

describe('item expressions', () => {
  it('select_one: nested ifs, zero-point and unscored choices fall through to 0', () => {
    const doc = newDocument('T')
    withFrequencyList(doc)
    const q = addSelect(doc, 'q1')
    expect(itemExpression(doc, q)).toBe(
      "if(${q1} = 'several', 1, if(${q1} = 'half', 2, if(${q1} = 'nearly', 3, 0)))"
    )
  })

  it('reverse-scored items are just different points per choice', () => {
    const doc = newDocument('T')
    doc.choiceLists.yn = { name: 'yn', choices: [{ name: 'yes' }, { name: 'no' }] }
    setPointsForChoice(doc, 'yn', 0, 0)
    setPointsForChoice(doc, 'yn', 1, 1)
    const q = addSelect(doc, 'satisfied', 'select_one', 'yn')
    expect(itemExpression(doc, q)).toBe("if(${satisfied} = 'no', 1, 0)")
  })

  it('select_multiple adds the points of every ticked choice', () => {
    const doc = newDocument('T')
    withFrequencyList(doc)
    const q = addSelect(doc, 'sym', 'select_multiple')
    expect(itemExpression(doc, q)).toBe(
      "(if(selected(${sym}, 'several'), 1, 0) + if(selected(${sym}, 'half'), 2, 0) + if(selected(${sym}, 'nearly'), 3, 0))"
    )
  })

  it('integer questions count their value, blank as 0', () => {
    const doc = newDocument('T')
    const q = createNode(doc, 'integer') as QuestionNode
    q.name = 'words'
    insertNode(doc, q, null)
    expect(itemExpression(doc, q)).toBe("if(string(${words}) = '', 0, number(${words}))")
  })

  it('quotes choice names safely', () => {
    const doc = newDocument('T')
    doc.choiceLists.l = { name: 'l', choices: [{ name: "it's" }] }
    setPointsForChoice(doc, 'l', 0, 2)
    const q = addSelect(doc, 'q', 'select_one', 'l')
    expect(itemExpression(doc, q)).toBe('if(${q} = "it\'s", 2, 0)')
  })
})

describe('bands', () => {
  it('picks the highest band whose minimum is reached', () => {
    expect(bandExpression('s', [
      { min: 0, label: 'Minimal' },
      { min: 10, label: 'Moderate' },
      { min: 5, label: 'Mild' },
    ])).toBe("if(${s} >= 10, 'Moderate', if(${s} >= 5, 'Mild', 'Minimal'))")
  })

  it('no bands → empty text', () => {
    expect(bandExpression('s', [])).toBe("''")
  })
})

describe('addScore / applyScores', () => {
  const phq = () => {
    const doc = newDocument('T')
    withFrequencyList(doc)
    for (let i = 1; i <= 9; i++) addSelect(doc, `q${i}`)
    const id = addScore(doc, null, undefined, {
      title: 'PHQ-9 total',
      items: Array.from({ length: 9 }, (_, i) => `q${i + 1}`),
      bands: [
        { min: 0, label: 'Minimal' }, { min: 5, label: 'Mild' }, { min: 10, label: 'Moderate' },
        { min: 15, label: 'Moderately severe' }, { min: 20, label: 'Severe' },
      ],
    })
    return { doc, id }
  }

  it('creates the score, band and result nodes with generated logic', () => {
    const { doc, id } = phq()
    const score = scoreNode(doc, id)
    expect(isScoreNode(score)).toBe(true)
    expect(score.name).toBe('score')
    expect(score.bind.calculation?.split(' + ')).toHaveLength(9)
    const names = doc.children.map((n) => n.name)
    expect(names.slice(-3)).toEqual(['score', 'score_band', 'score_result'])
    const band = doc.children.find((n) => n.name === 'score_band') as QuestionNode
    expect(band.bind.calculation).toContain("if(${score} >= 20, 'Severe'")
    const result = doc.children.find((n) => n.name === 'score_result') as QuestionNode
    expect(result.label?.default).toBe('**PHQ-9 total:** ${score} / 27 — ${score_band}')
    expect(maxScore(doc, readScoreSpec(score)!)).toBe(27)
  })

  it('regenerates when points change, and is idempotent', () => {
    const { doc, id } = phq()
    expect(applyScores(doc)).toBe(false)
    setPointsForChoice(doc, 'freq', 3, 5)
    expect(applyScores(doc)).toBe(true)
    const score = scoreNode(doc, id)
    expect(score.bind.calculation).toContain("${q1} = 'nearly', 5")
    const result = doc.children.find((n) => n.name === 'score_result') as QuestionNode
    expect(result.label?.default).toContain('/ 45')
  })

  it('ignores items that no longer exist or are ambiguous', () => {
    const { doc, id } = phq()
    const score = scoreNode(doc, id)
    const spec = readScoreSpec(score)!
    writeScoreSpec(score, { ...spec, items: ['q1', 'gone'] })
    applyScores(doc)
    expect(score.bind.calculation?.split(' + ')).toHaveLength(1)
  })

  it('a score with nothing scored yet is 0', () => {
    const doc = newDocument('T')
    const id = addScore(doc, null, undefined)
    expect(scoreNode(doc, id).bind.calculation).toBe('0')
  })

  it('writes the result text into every form language', () => {
    const { doc } = phq()
    doc.languages = ['English (en)', 'Telugu (te)']
    applyScores(doc)
    const result = doc.children.find((n) => n.name === 'score_result') as QuestionNode
    expect(result.label?.['English (en)']).toContain('${score}')
    expect(result.label?.['Telugu (te)']).toContain('${score}')
  })

  it('renameScore keeps helpers linked', () => {
    const { doc, id } = phq()
    renameScore(doc, scoreNode(doc, id), 'phq9_total')
    const names = doc.children.map((n) => n.name)
    expect(names.slice(-3)).toEqual(['phq9_total', 'phq9_total_band', 'phq9_total_result'])
    const band = doc.children.find((n) => n.name === 'phq9_total_band') as QuestionNode
    expect(band.bind.calculation).toContain('${phq9_total}')
  })

  it('a corrupt spec is read as empty rather than throwing', () => {
    const doc = newDocument('T')
    const q = createNode(doc, 'calculate') as QuestionNode
    q.customColumns = { score: '{not json' }
    insertNode(doc, q, null)
    expect(readScoreSpec(q)?.items).toEqual([])
    expect(() => applyScores(doc)).not.toThrow()
  })
})
