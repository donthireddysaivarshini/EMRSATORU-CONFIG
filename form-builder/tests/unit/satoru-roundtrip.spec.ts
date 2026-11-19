// Satoru evaluation: import every live Satoru form into Form Forge, export it,
// and dump what came out so it can be converted with cht-conf and diffed.
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { it } from 'vitest'

import { parseXForm } from '@/core/xform/parser'
import { serializeXForm } from '@/core/xform/serializer'
import { readXlsForm, writeXlsForm } from '@/core/xlsform'
import { validateDocument } from '@/core/validate'
import { normalizeDefaultContent } from '@/core/model/translations'

const SRC = process.env.SATORU_FORMS as string | undefined
const OUT = process.env.SATORU_OUT as string | undefined

// Evaluation harness: runs only when pointed at a forms folder.
it.skipIf(SRC === undefined || OUT === undefined)('round-trips Satoru forms', { timeout: 300_000 }, async () => {
  const report: Record<string, unknown> = {}
  for (const kind of ['xml', 'xlsx'] as const) {
    const dir = join(OUT as string, kind)
    mkdirSync(dir, { recursive: true })
    for (const f of readdirSync(SRC as string).filter(n => n.endsWith(`.${kind}`))) {
      const name = f.replace(/\.(xml|xlsx)$/, '')
      const entry: Record<string, unknown> = {}
      try {
        const res = kind === 'xml'
          ? parseXForm(readFileSync(join(SRC as string, f), 'utf8'))
          : await readXlsForm((b => b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength))(readFileSync(join(SRC as string, f))) as ArrayBuffer)
        entry.importIssues = res.issues.map(i => `${i.severity}: ${i.code}: ${i.message}`)
        if (res.document === null) { report[`${kind}/${name}`] = entry; continue }
        normalizeDefaultContent(res.document)
        entry.validateIssues = validateDocument(res.document)
          .map(i => `${i.severity}: ${i.code}: ${i.message}`)
        writeFileSync(join(dir, `${name}.xlsx`), await writeXlsForm(res.document))
        const ser = serializeXForm(res.document)
        writeFileSync(join(dir, `${name}.ff.xml`), ser.xml)
      } catch (e) {
        entry.crash = String((e as Error).stack ?? e)
      }
      report[`${kind}/${name}`] = entry
    }
  }
  writeFileSync(join(OUT as string, 'report.json'), JSON.stringify(report, null, 2))
})
