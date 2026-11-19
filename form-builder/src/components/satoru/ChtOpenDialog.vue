<script setup lang="ts">
/**
 * Satoru: pick a live CHT form and open it in the builder. The form's XML
 * and media come from the CHT server; a local draft of the same form can be
 * reopened instead of being overwritten.
 */
import Button from 'primevue/button'
import Dialog from 'primevue/dialog'
import IconField from 'primevue/iconfield'
import InputIcon from 'primevue/inputicon'
import InputText from 'primevue/inputtext'
import Message from 'primevue/message'
import Tag from 'primevue/tag'
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { attachmentRefsFor } from '@/core/model/attachment-role'
import { normalizeDefaultContent } from '@/core/model/translations'
import { parseXForm } from '@/core/xform/parser'
import { useAppI18n } from '@/i18n'
import type { FormRecord } from '@/persistence/db'
import * as formsRepo from '@/persistence/forms-repo'
import { ChtError, getFormMedia, getFormXml, listForms, type ChtForm } from '@/satoru/cht'

const visible = defineModel<boolean>('visible', { required: true })
const { t } = useAppI18n()
const router = useRouter()

const forms = ref<ChtForm[]>([])
const drafts = ref<FormRecord[]>([])
const loading = ref(false)
const opening = ref<string | null>(null)
const error = ref<string | null>(null)
const search = ref('')

const message = (err: unknown): string =>
  err instanceof ChtError ? err.message : t('satoru.open.failed')

const load = async (): Promise<void> => {
  loading.value = true
  error.value = null
  try {
    const [live, local] = await Promise.all([listForms(), formsRepo.listForms()])
    forms.value = live
    drafts.value = local
  } catch (err) {
    error.value = message(err)
  } finally {
    loading.value = false
  }
}

watch(visible, (open) => { if (open) void load() }, { immediate: true })

const shown = computed(() => {
  const q = search.value.trim().toLowerCase()
  return forms.value
    .filter((f) => q === '' || f.title.toLowerCase().includes(q) || f.id.includes(q))
    .map((f) => ({ ...f, draft: drafts.value.find((d) => d.formId === f.id) }))
})

const openDraft = async (record: FormRecord): Promise<void> => {
  visible.value = false
  await router.push({ name: 'editor', params: { formId: record.id } })
}

/** Load the live version from CHT (replacing the local draft when there is one). */
const openLive = async (form: ChtForm, draft?: FormRecord): Promise<void> => {
  opening.value = form.id
  error.value = null
  try {
    const xml = await getFormXml(form.id)
    const { document, issues } = parseXForm(xml)
    const fatal = issues.find((i) => i.severity === 'error')
    if (document === null || fatal !== undefined) {
      throw new Error(fatal?.message ?? t('satoru.open.failed'))
    }
    normalizeDefaultContent(document)
    if (document.settings.formId === undefined || document.settings.formId === '') document.settings.formId = form.id
    if (document.settings.formTitle === undefined || document.settings.formTitle === '') document.settings.formTitle = form.title
    const media = await Promise.all(form.media.map(async (filename) => {
      const blob = await getFormMedia(form.id, filename)
      return { filename, mediatype: blob.type || 'application/octet-stream', blob }
    }))
    document.attachments = attachmentRefsFor(media)
    const record = draft === undefined
      ? await formsRepo.createFormWithArchiveAttachments(document, media)
      : await formsRepo.replaceFormWithArchiveAttachments(draft.id, document, media)
    visible.value = false
    await router.push({ name: 'editor', params: { formId: record.id } })
  } catch (err) {
    error.value = err instanceof Error && !(err instanceof ChtError) ? err.message : message(err)
  } finally {
    opening.value = null
  }
}
</script>

<template>
  <Dialog
    v-model:visible="visible"
    modal
    :header="t('satoru.open.title')"
    class="cht-open-dialog"
    :style="{ width: 'min(42rem, 96vw)' }"
    data-testid="cht-open-dialog"
  >
    <p class="intro">{{ t('satoru.open.intro') }}</p>
    <IconField class="search">
      <InputIcon class="pi pi-search" />
      <InputText
        v-model="search"
        :placeholder="t('satoru.open.search')"
        :aria-label="t('satoru.open.search')"
        fluid
        data-testid="cht-open-search"
      />
    </IconField>

    <Message v-if="error" severity="error" :closable="false" class="error" data-testid="cht-open-error">{{ error }}</Message>

    <div v-if="loading" class="state"><i class="pi pi-spin pi-spinner" /> {{ t('satoru.open.loading') }}</div>
    <div v-else-if="!error && shown.length === 0" class="state">{{ t('satoru.open.empty') }}</div>

    <ul v-else class="form-list">
      <li v-for="f in shown" :key="f.id" class="form-row" :data-testid="`cht-form-${f.id}`">
        <div class="form-main">
          <span class="form-title">{{ f.title }}</span>
          <span class="form-meta">
            <code>{{ f.id }}</code>
            <span>{{ t('satoru.open.reports', { count: f.reports }, f.reports) }}</span>
            <Tag v-if="f.archived" severity="secondary" :value="t('satoru.open.archived')" />
          </span>
        </div>
        <div class="form-actions">
          <Button
            v-if="f.draft"
            :label="t('satoru.open.openDraft')"
            severity="secondary"
            size="small"
            :data-testid="`cht-open-draft-${f.id}`"
            @click="openDraft(f.draft)"
          />
          <Button
            :label="f.draft ? t('satoru.open.reloadLive') : t('satoru.open.open')"
            :icon="opening === f.id ? 'pi pi-spin pi-spinner' : 'pi pi-arrow-right'"
            icon-pos="right"
            size="small"
            :severity="f.draft ? 'secondary' : 'primary'"
            :outlined="f.draft !== undefined"
            :disabled="opening !== null"
            :data-testid="`cht-open-${f.id}`"
            @click="openLive(f, f.draft)"
          />
        </div>
      </li>
    </ul>
  </Dialog>
</template>

<style scoped>
.intro {
  margin: 0 0 var(--odk-spacing-m);
  color: var(--odk-muted-text-color);
}

.search {
  margin-bottom: var(--odk-spacing-m);
}

.error {
  margin-bottom: var(--odk-spacing-m);
}

.state {
  padding: var(--odk-spacing-l) 0;
  text-align: center;
  color: var(--odk-muted-text-color);
}

.form-list {
  list-style: none;
  margin: 0;
  padding: 0;
  max-height: 55vh;
  overflow-y: auto;
}

.form-row {
  display: flex;
  gap: var(--odk-spacing-m);
  align-items: center;
  justify-content: space-between;
  padding: var(--odk-spacing-m) 0;
  border-bottom: 1px solid var(--odk-border-color);
}

.form-row:last-child {
  border-bottom: 0;
}

.form-main {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.form-title {
  font-weight: 600;
}

.form-meta {
  display: flex;
  flex-wrap: wrap;
  gap: var(--odk-spacing-s);
  align-items: center;
  font-size: var(--odk-hint-font-size);
  color: var(--odk-muted-text-color);
}

.form-actions {
  display: flex;
  gap: var(--odk-spacing-s);
  flex-shrink: 0;
}
</style>
