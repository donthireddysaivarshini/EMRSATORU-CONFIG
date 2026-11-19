import { describe, expect, it } from 'vitest'

import { createNode, newDocument } from '../model/factory'
import { insertNode } from '../model/ops'
import type { GroupNode, QuestionNode } from '../model/types'
import { validateDocument } from '../validate'
import { addParticipantLink, hasParticipantLink } from './inputs'

describe('participant link (CHT inputs block)', () => {
  it('adds the inputs block and patient calculations at the top', () => {
    const doc = newDocument('T')
    insertNode(doc, createNode(doc, 'text'), null)
    expect(hasParticipantLink(doc)).toBe(false)
    expect(addParticipantLink(doc)).toBe(true)
    expect(hasParticipantLink(doc)).toBe(true)
    expect(doc.children.map((n) => n.name).slice(0, 6)).toEqual(
      ['inputs', 'patient_uuid', 'patient_id', 'patient_name', 'screened_by', 'screened_by_name']
    )
    const contact = (doc.children[0] as GroupNode).children.find((n) => n.name === 'contact') as GroupNode
    const id = contact.children[0] as QuestionNode
    expect(id.type).toBe('db:person')
    expect(id.body.appearance).toBe('select-contact type-participant')
    expect(contact.children.slice(1).every((n) => n.kind === 'question' && n.type === 'hidden')).toBe(true)
  })

  it('is idempotent', () => {
    const doc = newDocument('T')
    addParticipantLink(doc)
    const before = JSON.stringify(doc)
    expect(addParticipantLink(doc)).toBe(false)
    expect(JSON.stringify(doc)).toBe(before)
  })

  it('leaves no validation errors (repeated "name" in user/contact is legal)', () => {
    const doc = newDocument('T')
    addParticipantLink(doc)
    expect(validateDocument(doc).filter((i) => i.severity === 'error')).toEqual([])
  })

  it('does not duplicate calculations the form already has', () => {
    const doc = newDocument('T')
    const q = createNode(doc, 'calculate') as QuestionNode
    q.name = 'patient_name'
    insertNode(doc, q, null)
    addParticipantLink(doc)
    expect(doc.children.filter((n) => n.name === 'patient_name')).toHaveLength(1)
  })
})
