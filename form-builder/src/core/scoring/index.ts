/**
 * Google-Forms-style scoring (Satoru fork).
 *
 * Authors give each answer choice a number of points and mark a "score"
 * calculation with the questions it adds up and its cut-off bands. This
 * module generates every scoring expression from that spec, so nobody types
 * XPath and the patterns are always the safe ones:
 *
 * - points live on choices as the XLSForm `points` column (`choice.extras`);
 * - a score is a `calculate` question whose `score` survey column holds the
 *   JSON spec; its calculation is regenerated from the spec on every edit;
 * - an optional band calculate (`<score>_band`) and result note
 *   (`<score>_result`) follow it, tagged via the `score_of` column.
 *
 * Generated expressions only produce numbers (the score) or plain labels
 * (the band) — never boolean text — and unanswered questions count as 0.
 * Pure TS: no Vue/Pinia/Dexie/i18n.
 */
import { createNode } from '../model/factory'
import { buildNodeIndex } from '../model/index-utils'
import { insertNode, visit } from '../model/ops'
import { primaryLang } from '../model/display'
import type { Choice, FormDocument, FormNode, LocalizedText, QuestionNode } from '../model/types'

export const POINTS_COLUMN = 'points'
export const SCORE_COLUMN = 'score'
export const SCORE_OF_COLUMN = 'score_of'

export interface ScoreBand {
  /** Inclusive lower bound; the band runs up to the next band's min. */
  min: number
  label: string
}

export interface ScoreSpec {
  /** Display title used in the result note, e.g. "PHQ-9 total". */
  title: string
  /** Names of the questions whose points are added up. */
  items: string[]
  /** Cut-off bands; may be empty. */
  bands: ScoreBand[]
}

export type ScorePart = 'band' | 'result'

const SCORABLE_TYPES = new Set(['select_one', 'select_multiple', 'integer', 'decimal'])

export const isScorableQuestion = (node: FormNode): node is QuestionNode =>
  node.kind === 'question' && SCORABLE_TYPES.has(node.type)

const plainColumn = (node: FormNode, column: string): string | undefined => {
  const value = node.customColumns?.[column]
  return typeof value === 'string' ? value : undefined
}

export const isScoreNode = (node: FormNode): node is QuestionNode =>
  node.kind === 'question' && node.type === 'calculate' && plainColumn(node, SCORE_COLUMN) !== undefined

export const readScoreSpec = (node: FormNode): ScoreSpec | null => {
  const raw = plainColumn(node, SCORE_COLUMN)
  if (raw === undefined) return null
  try {
    const parsed = JSON.parse(raw) as Partial<ScoreSpec>
    return {
      title: typeof parsed.title === 'string' ? parsed.title : node.name,
      items: Array.isArray(parsed.items) ? parsed.items.filter((i): i is string => typeof i === 'string') : [],
      bands: Array.isArray(parsed.bands)
        ? parsed.bands
          .filter((b): b is ScoreBand => typeof b?.min === 'number' && Number.isFinite(b.min) && typeof b?.label === 'string')
          .map((b) => ({ min: b.min, label: b.label }))
        : [],
    }
  } catch {
    return { title: node.name, items: [], bands: [] }
  }
}

export const writeScoreSpec = (node: FormNode, spec: ScoreSpec): void => {
  (node.customColumns ??= {})[SCORE_COLUMN] = JSON.stringify(spec)
}

export const findScoreByName = (doc: FormDocument, name: string): QuestionNode | null => {
  let found: QuestionNode | null = null
  visit(doc.children, (node) => {
    if (node.name === name && isScoreNode(node)) { found = node; return false }
    return undefined
  })
  return found
}

/** Which part of which score a generated helper node is, if any. */
export const scorePartOf = (node: FormNode): { scoreName: string, part: ScorePart } | null => {
  const of = plainColumn(node, SCORE_OF_COLUMN)
  if (of === undefined) return null
  const part: ScorePart = node.kind === 'question' && node.type === 'note' ? 'result' : 'band'
  return { scoreName: of, part }
}

export const choicePoints = (choice: Choice): number | undefined => {
  const raw = choice.extras?.[POINTS_COLUMN]
  if (raw === undefined || raw.trim() === '') return undefined
  const n = Number(raw)
  return Number.isFinite(n) ? n : undefined
}

export const setChoicePoints = (choice: Choice, points: number | undefined): void => {
  if (points === undefined || !Number.isFinite(points)) {
    if (choice.extras !== undefined) {
      delete choice.extras[POINTS_COLUMN]
      if (Object.keys(choice.extras).length === 0) delete choice.extras
    }
    return
  }
  (choice.extras ??= {})[POINTS_COLUMN] = String(points)
}

/** Make sure a choice list carries the `points` column in its XLSForm column order. */
const ensurePointsColumn = (doc: FormDocument, listName: string): void => {
  const list = doc.choiceLists[listName]
  if (list === undefined) return
  const order = (list.extraColumnOrder ??= [])
  if (!order.includes(POINTS_COLUMN)) order.push(POINTS_COLUMN)
}

export const setPointsForChoice = (doc: FormDocument, listName: string, index: number, points: number | undefined): void => {
  const choice = doc.choiceLists[listName]?.choices[index]
  if (choice === undefined) return
  setChoicePoints(choice, points)
  if (points !== undefined) ensurePointsColumn(doc, listName)
}

const fmt = (n: number): string => (Number.isInteger(n) ? String(n) : String(Number(n.toFixed(6))))
const quote = (value: string): string => (value.includes("'") ? `"${value}"` : `'${value}'`)

/** Points expression for one question, or null when it contributes nothing. */
export const itemExpression = (doc: FormDocument, q: QuestionNode): string | null => {
  const ref = `\${${q.name}}`
  if (q.type === 'integer' || q.type === 'decimal') {
    return `if(string(${ref}) = '', 0, number(${ref}))`
  }
  const choices = q.listRef !== undefined ? doc.choiceLists[q.listRef]?.choices ?? [] : []
  const scored = choices
    .map((c) => ({ name: c.name, points: choicePoints(c) }))
    .filter((c): c is { name: string, points: number } => c.points !== undefined && c.points !== 0)
  if (scored.length === 0) return null
  if (q.type === 'select_multiple') {
    return '(' + scored.map((c) => `if(selected(${ref}, ${quote(c.name)}), ${fmt(c.points)}, 0)`).join(' + ') + ')'
  }
  return scored.reduceRight(
    (acc, c) => `if(${ref} = ${quote(c.name)}, ${fmt(c.points)}, ${acc})`,
    '0'
  )
}

/** Highest reachable points for one question (unbounded numeric → undefined). */
export const itemMaxPoints = (doc: FormDocument, q: QuestionNode): number | undefined => {
  if (q.type === 'integer' || q.type === 'decimal') return undefined
  const points = (q.listRef !== undefined ? doc.choiceLists[q.listRef]?.choices ?? [] : [])
    .map(choicePoints)
    .filter((p): p is number => p !== undefined)
  if (points.length === 0) return 0
  if (q.type === 'select_multiple') return points.filter((p) => p > 0).reduce((a, b) => a + b, 0)
  return Math.max(0, ...points)
}

const resolveItems = (doc: FormDocument, spec: ScoreSpec): QuestionNode[] => {
  const index = buildNodeIndex(doc)
  const out: QuestionNode[] = []
  for (const name of spec.items) {
    const entries = index.byName.get(name)
    if (entries?.length !== 1) continue
    const node = entries[0].node
    if (isScorableQuestion(node)) out.push(node)
  }
  return out
}

export const scoreExpression = (doc: FormDocument, spec: ScoreSpec): string => {
  const parts = resolveItems(doc, spec)
    .map((q) => itemExpression(doc, q))
    .filter((e): e is string => e !== null)
  return parts.length === 0 ? '0' : parts.join(' + ')
}

export const maxScore = (doc: FormDocument, spec: ScoreSpec): number | undefined => {
  let total = 0
  for (const q of resolveItems(doc, spec)) {
    const m = itemMaxPoints(doc, q)
    if (m === undefined) return undefined
    total += m
  }
  return total
}

export const bandExpression = (scoreName: string, bands: ScoreBand[]): string => {
  if (bands.length === 0) return "''"
  const sorted = [...bands].sort((a, b) => b.min - a.min)
  const lowest = sorted[sorted.length - 1]
  return sorted.slice(0, -1).reduceRight(
    (acc, b) => `if(\${${scoreName}} >= ${fmt(b.min)}, ${quote(b.label)}, ${acc})`,
    quote(lowest.label)
  )
}

const resultLabel = (doc: FormDocument, scoreName: string, spec: ScoreSpec, hasBand: boolean): string => {
  const max = maxScore(doc, spec)
  const outOf = max !== undefined ? ` / ${fmt(max)}` : ''
  const band = hasBand && spec.bands.length > 0 ? ` — \${${scoreName}_band}` : ''
  return `**${spec.title}:** \${${scoreName}}${outOf}${band}`
}

const allLangsText = (doc: FormDocument, text: string, existing?: LocalizedText): LocalizedText => {
  const langs = doc.languages.length > 0 ? doc.languages : [primaryLang(doc)]
  const out: LocalizedText = { ...existing }
  for (const lang of langs) out[lang] = text
  return out
}

/**
 * Regenerate every score's calculation, band and result text from its spec
 * and the current choice points. Idempotent; safe to run after every edit.
 * Returns true when anything changed.
 */
export const applyScores = (doc: FormDocument): boolean => {
  const scores: Array<{ node: QuestionNode, spec: ScoreSpec }> = []
  const helpers = new Map<string, Partial<Record<ScorePart, QuestionNode>>>()
  visit(doc.children, (node) => {
    if (isScoreNode(node)) {
      const spec = readScoreSpec(node)
      if (spec !== null) scores.push({ node, spec })
    }
    const part = scorePartOf(node)
    if (part !== null && node.kind === 'question') {
      const entry = helpers.get(part.scoreName) ?? {}
      entry[part.part] = node
      helpers.set(part.scoreName, entry)
    }
    return undefined
  })

  let changed = false
  for (const { node, spec } of scores) {
    const calc = scoreExpression(doc, spec)
    if (node.bind.calculation !== calc) { node.bind.calculation = calc; changed = true }
    const parts = helpers.get(node.name) ?? {}
    if (parts.band !== undefined) {
      const bandCalc = bandExpression(node.name, spec.bands)
      if (parts.band.bind.calculation !== bandCalc) { parts.band.bind.calculation = bandCalc; changed = true }
    }
    if (parts.result !== undefined) {
      const text = resultLabel(doc, node.name, spec, parts.band !== undefined)
      const label = allLangsText(doc, text, parts.result.label)
      if (JSON.stringify(label) !== JSON.stringify(parts.result.label)) { parts.result.label = label; changed = true }
    }
  }
  return changed
}

/**
 * Insert a new score (calculation + band + result note) at the given place.
 * Returns the score node's id.
 */
export const addScore = (
  doc: FormDocument,
  parentId: string | null,
  index: number | undefined,
  init: Partial<ScoreSpec> = {}
): string => {
  const score = createNode(doc, 'calculate') as QuestionNode
  score.name = uniqueScoreName(doc)
  writeScoreSpec(score, {
    title: init.title ?? 'Total score',
    items: init.items ?? [],
    bands: init.bands ?? [],
  })
  insertNode(doc, score, parentId, index)

  const band = createNode(doc, 'calculate') as QuestionNode
  band.name = `${score.name}_band`
  ;(band.customColumns ??= {})[SCORE_OF_COLUMN] = score.name
  insertNode(doc, band, parentId, index === undefined ? undefined : index + 1)

  const result = createNode(doc, 'note') as QuestionNode
  result.name = `${score.name}_result`
  ;(result.customColumns ??= {})[SCORE_OF_COLUMN] = score.name
  insertNode(doc, result, parentId, index === undefined ? undefined : index + 2)

  applyScores(doc)
  return score.id
}

const uniqueScoreName = (doc: FormDocument): string => {
  const taken = new Set(buildNodeIndex(doc).byName.keys())
  if (!taken.has('score')) return 'score'
  for (let i = 2; ; i++) if (!taken.has(`score_${i}`)) return `score_${i}`
}

/** Rename a score and keep its helper nodes and their tags in step. */
export const renameScore = (doc: FormDocument, scoreNode: QuestionNode, newName: string): void => {
  const old = scoreNode.name
  scoreNode.name = newName
  visit(doc.children, (node) => {
    if (plainColumn(node, SCORE_OF_COLUMN) !== old) return undefined
    ;(node.customColumns ??= {})[SCORE_OF_COLUMN] = newName
    if (node.name === `${old}_band`) node.name = `${newName}_band`
    if (node.name === `${old}_result`) node.name = `${newName}_result`
    return undefined
  })
  applyScores(doc)
}
