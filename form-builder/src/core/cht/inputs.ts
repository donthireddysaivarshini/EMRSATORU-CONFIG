/**
 * Satoru: the standard CHT "inputs" block that links a form to the person it
 * is filled for. CHT fills these hidden fields from the contact the user
 * picked; the calculations after the block expose them to the rest of the
 * form. Same shape as the live Satoru scale forms (e.g. phq9).
 * Pure TS: no Vue/Pinia/Dexie/i18n.
 */
import { createNode } from '../model/factory'
import { primaryLang } from '../model/display'
import type { FormDocument, FormNode, GroupNode, QuestionNode } from '../model/types'

export const hasParticipantLink = (doc: FormDocument): boolean => {
  const inputs = doc.children.find((n) => n.name === 'inputs')
  if (inputs === undefined || inputs.kind !== 'group') return false
  const contact = inputs.children.find((n) => n.name === 'contact')
  return contact !== undefined && contact.kind === 'group' &&
    contact.children.some((n) => n.kind === 'question' && n.name === '_id' && n.type === 'db:person')
}

const question = (doc: FormDocument, type: string, name: string, extra: Partial<QuestionNode> = {}): QuestionNode => {
  const q = createNode(doc, type) as QuestionNode
  q.name = name
  delete q.label
  return Object.assign(q, extra)
}

const group = (doc: FormDocument, name: string, label: string, children: FormNode[]): GroupNode => {
  const g = createNode(doc, 'group') as GroupNode
  g.name = name
  g.label = { [primaryLang(doc)]: label }
  g.body = { ...g.body, appearance: 'field-list' }
  g.children = children
  return g
}

/**
 * Insert the inputs block at the top of the form, plus patient_* / screened_by
 * calculations. Does nothing when the form is already linked. Returns true
 * when it changed the form.
 */
export const addParticipantLink = (doc: FormDocument, contactType = 'participant'): boolean => {
  if (hasParticipantLink(doc)) return false
  const lang = primaryLang(doc)
  const hidden = (name: string): QuestionNode => question(doc, 'hidden', name)

  const inputs = group(doc, 'inputs', 'Participant', [
    hidden('source'),
    hidden('source_id'),
    group(doc, 'user', 'User', [hidden('contact_id'), hidden('name')]),
    group(doc, 'contact', 'Select participant', [
      question(doc, 'db:person', '_id', {
        label: { [lang]: 'Select participant' },
        body: { appearance: `select-contact type-${contactType}` },
      }),
      hidden('patient_id'),
      hidden('name'),
      hidden('date_of_birth'),
      hidden('sex'),
      hidden('age'),
      hidden('phone'),
    ]),
  ])
  const calc = (name: string, calculation: string): QuestionNode =>
    question(doc, 'calculate', name, { bind: { calculation } })
  const taken = new Set<string>()
  const walk = (nodes: FormNode[]): void => {
    for (const n of nodes) { taken.add(n.name); if (n.kind !== 'question') walk(n.children) }
  }
  walk(doc.children)
  const calcs = [
    calc('patient_uuid', '../inputs/contact/_id'),
    calc('patient_id', 'coalesce(../inputs/contact/patient_id, ../inputs/contact/_id)'),
    calc('patient_name', '../inputs/contact/name'),
    calc('screened_by', '../inputs/user/contact_id'),
    calc('screened_by_name', '../inputs/user/name'),
  ].filter((c) => !taken.has(c.name))

  doc.children.unshift(inputs, ...calcs)
  return true
}
