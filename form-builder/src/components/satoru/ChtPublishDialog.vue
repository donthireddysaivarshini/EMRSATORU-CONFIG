<script setup lang="ts">
/**
 * Satoru: send the open form to CHT. Nothing is written to CHT here — the
 * XLSForm goes to the forms panel's checks, and the admin is taken to its
 * review screen, which runs every safety check and has the real Publish
 * button.
 */
import Button from 'primevue/button'
import Dialog from 'primevue/dialog'
import InputText from 'primevue/inputtext'
import Message from 'primevue/message'
import SelectButton from 'primevue/selectbutton'
import { computed, ref, watch } from 'vue'

import { addParticipantLink, hasParticipantLink } from '@/core/cht/inputs'
import { bumpVersion } from '@/core/model/version'
import { writeXlsForm } from '@/core/xlsform'
import { useAppI18n } from '@/i18n'
import * as attachmentsRepo from '@/persistence/attachments-repo'
import { ChtError, listForms, submitForChecks, type ChtForm } from '@/satoru/cht'
import { useFormStore } from '@/stores/form'

const visible = defineModel<boolean>('visible', { required: true })
const { t } = useAppI18n()
const form = useFormStore()

const FORM_ID_RE = /^[a-z][a-z0-9_]{1,62}$/

const live = ref<ChtForm[] | null>(null)
const loadError = ref<string | null>(null)
const sending = ref(false)
const sendError = ref<string | null>(null)
const title = ref('')
const context = ref<'person' | 'place'>('person')

const formId = computed(() => form.doc?.settings.formId ?? '')
const idValid = computed(() => FORM_ID_RE.test(formId.value))
const existing = computed(() => live.value?.find((f) => f.id === formId.value))
const errors = computed(() => form.issues.filter((i) => i.severity === 'error'))
const linked = computed(() => form.doc !== null && hasParticipantLink(form.doc))
const link = (): void => {
  form.mutate(t('satoru.publish.undoLink'), (d) => { addParticipantLink(d) })
}
const canSend = computed(() =>
  live.value !== null && idValid.value && errors.value.length === 0 && !sending.value &&
  (existing.value !== undefined || title.value.trim() !== '')
)

watch(visible, async (open) => {
  if (!open) return
  sendError.value = null
  loadError.value = null
  live.value = null
  title.value = form.doc?.settings.formTitle ?? ''
  try {
    live.value = await listForms()
  } catch (err) {
    loadError.value = err instanceof ChtError ? err.message : t('satoru.publish.failed')
  }
}, { immediate: true })

const contextOptions = computed(() => [
  { value: 'person', label: t('satoru.publish.forPerson') },
  { value: 'place', label: t('satoru.publish.forPlace') },
])

const send = async (): Promise<void> => {
  if (!canSend.value || form.doc === null) return
  sending.value = true
  sendError.value = null
  try {
    // A new version number for every publish, so reports show which
    // version of the form they came from.
    form.mutate(t('satoru.publish.undoVersion'), (d) => { d.settings.version = bumpVersion(d.settings.version) })
    const xlsx = await writeXlsForm(form.doc)
    const media = form.recordId === null
      ? []
      : (await attachmentsRepo.listAttachments(form.recordId)).map((a) => ({ filename: a.filename, blob: a.blob }))
    const reviewUrl = await submitForChecks({
      formId: formId.value,
      xlsx,
      replace: existing.value !== undefined,
      title: title.value.trim(),
      context: context.value,
      media,
    })
    window.location.assign(reviewUrl)
  } catch (err) {
    sendError.value = err instanceof ChtError ? err.message : t('satoru.publish.failed')
    sending.value = false
  }
}
</script>

<template>
  <Dialog
    v-model:visible="visible"
    modal
    :header="t('satoru.publish.title')"
    :style="{ width: 'min(36rem, 96vw)' }"
    data-testid="cht-publish-dialog"
  >
    <ol class="steps">
      <li>{{ t('satoru.publish.step1') }}</li>
      <li>{{ t('satoru.publish.step2') }}</li>
      <li>{{ t('satoru.publish.step3') }}</li>
    </ol>

    <Message v-if="loadError" severity="error" :closable="false">{{ loadError }}</Message>

    <template v-else>
      <Message v-if="!idValid" severity="error" :closable="false" data-testid="cht-publish-bad-id">
        {{ t('satoru.publish.badId', { id: formId || '—' }) }}
      </Message>
      <Message v-else-if="errors.length > 0" severity="error" :closable="false" data-testid="cht-publish-errors">
        {{ t('satoru.publish.hasErrors', { count: errors.length }, errors.length) }}
      </Message>

      <Message v-if="!linked" severity="warn" :closable="false" class="link-warning" data-testid="cht-publish-no-link">
        <div class="link-warning-body">
          <span>{{ t('satoru.publish.noLink') }}</span>
          <Button :label="t('satoru.publish.linkButton')" icon="pi pi-user-plus" size="small" data-testid="cht-publish-link" @click="link" />
        </div>
      </Message>

      <div v-if="live === null" class="state"><i class="pi pi-spin pi-spinner" /> {{ t('satoru.publish.loading') }}</div>

      <div v-else-if="existing" class="summary" data-testid="cht-publish-replace">
        <i class="pi pi-sync" />
        <div>
          <strong>{{ t('satoru.publish.replaceTitle', { title: existing.title }) }}</strong>
          <p>{{ t('satoru.publish.replaceHint', { id: existing.id, count: existing.reports }, existing.reports) }}</p>
        </div>
      </div>

      <div v-else class="new-form" data-testid="cht-publish-new">
        <div class="summary">
          <i class="pi pi-plus-circle" />
          <div>
            <strong>{{ t('satoru.publish.newTitle') }}</strong>
            <p>{{ t('satoru.publish.newHint', { id: formId }) }}</p>
          </div>
        </div>
        <label class="field">
          <span>{{ t('satoru.publish.formTitle') }}</span>
          <InputText v-model="title" fluid data-testid="cht-publish-title" />
        </label>
        <div class="field">
          <span>{{ t('satoru.publish.filledFor') }}</span>
          <SelectButton
            v-model="context"
            :options="contextOptions"
            option-label="label"
            option-value="value"
            :allow-empty="false"
            data-testid="cht-publish-context"
          />
        </div>
      </div>

      <Message v-if="sendError" severity="error" :closable="false" data-testid="cht-publish-error">{{ sendError }}</Message>
    </template>

    <template #footer>
      <Button :label="t('satoru.publish.cancel')" severity="secondary" text @click="visible = false" />
      <Button
        :label="t('satoru.publish.send')"
        :icon="sending ? 'pi pi-spin pi-spinner' : 'pi pi-shield'"
        :disabled="!canSend"
        data-testid="cht-publish-send"
        @click="send"
      />
    </template>
  </Dialog>
</template>

<style scoped>
.steps {
  margin: 0 0 var(--odk-spacing-l);
  padding-inline-start: 1.25rem;
  color: var(--odk-muted-text-color);
  line-height: 1.6;
}

.state {
  padding: var(--odk-spacing-l) 0;
  text-align: center;
  color: var(--odk-muted-text-color);
}

.summary {
  display: flex;
  gap: var(--odk-spacing-m);
  align-items: flex-start;
  padding: var(--odk-spacing-m);
  border: 1px solid var(--odk-border-color);
  border-radius: var(--odk-radius);
  margin-bottom: var(--odk-spacing-m);
}

.summary i {
  margin-top: 3px;
  color: var(--p-primary-color);
}

.summary p {
  margin: 2px 0 0;
  font-size: var(--odk-hint-font-size);
  color: var(--odk-muted-text-color);
}

.link-warning {
  margin-bottom: var(--odk-spacing-m);
}

.link-warning-body {
  display: flex;
  flex-wrap: wrap;
  gap: var(--odk-spacing-s);
  align-items: center;
  justify-content: space-between;
}

.new-form {
  display: flex;
  flex-direction: column;
  gap: var(--odk-spacing-m);
}

.field {
  display: flex;
  flex-direction: column;
  gap: var(--odk-spacing-s);
}

.field > span {
  font-weight: 600;
}
</style>
