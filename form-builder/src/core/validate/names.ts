import { buildNodeIndex } from '../model/index-utils'
import type { FormDocument } from '../model/types'
import type { Issue } from './issues'

/**
 * ODK field names must be valid XML element names; pyxform additionally
 * allows dots and dashes after the first character.
 */
export const NAME_RE = /^[A-Za-z_][A-Za-z0-9._-]*$/

const RESERVED_NAMES = new Set(['meta', 'instanceID', 'instanceName'])

export const validateNames = (doc: FormDocument): Issue[] => {
  const issues: Issue[] = []
  const index = buildNodeIndex(doc)
  let serialized: string | undefined
  const isReferenced = (name: string): boolean =>
    (serialized ??= JSON.stringify(doc)).includes(`\${${name}}`)

  for (const [name, entries] of index.byName) {
    for (const entry of entries) {
      if (!NAME_RE.test(name)) {
        issues.push({
          severity: 'error',
          code: 'name.invalid',
          message: `"${name}" is not a valid field name. Names must start with a letter or underscore and contain only letters, numbers, dots, dashes and underscores.`,
          scope: { nodeId: entry.node.id },
        })
      }
      // Reserved only at the top level: CHT forms legitimately use inputs/meta.
      if (RESERVED_NAMES.has(name) && entry.ancestors.length === 0) {
        issues.push({
          severity: 'error',
          code: 'name.reserved',
          message: `"${name}" is reserved for form metadata.`,
          scope: { nodeId: entry.node.id },
        })
      }
    }
    if (entries.length > 1) {
      // pyxform (and CHT's fork) rejects duplicate names among siblings, and
      // a ${name} reference to a name used in more than one branch ("There
      // are multiple survey elements with this name"). The same name in
      // different branches is otherwise legal — CHT forms rely on it
      // (inputs/user/name next to inputs/contact/name).
      const parentOf = (e: typeof entries[number]): string => e.ancestors.at(-1) ?? ''
      const siblingDup = new Set(entries.map(parentOf)).size < entries.length
      const referenced = siblingDup ? false : isReferenced(name)
      if (siblingDup || referenced) {
        for (const entry of entries) {
          issues.push({
            severity: 'error',
            code: 'name.duplicate',
            message: siblingDup
              ? `Field name "${name}" is used ${entries.length} times. Names must be unique within a form.`
              : `Field name "${name}" is used ${entries.length} times and \${${name}} is referenced, so the reference is ambiguous. Rename one of them.`,
            scope: { nodeId: entry.node.id },
          })
        }
      }
    }
  }

  return issues
}
