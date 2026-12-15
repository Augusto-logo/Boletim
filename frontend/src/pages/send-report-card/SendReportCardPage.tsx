import { useEffect, useState } from 'react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { errorMessage, reportCardOptionsErrorMessage } from '@utils/errors'
import { getReportCardSelectionOptions, sendReportCard } from './services'
import type { ReportCardSelectionOptions } from './types'
import {
  normalizeDdd,
  normalizeLocalPhone,
  phoneValidationMessage,
  responsiblePhone,
  validResponsiblePhone,
} from './utils'

type Feedback = { variant: 'success' | 'error'; message: string }

const selectClass =
  'border-boletim-border bg-boletim-surface text-boletim-text h-10 w-full rounded-md border px-3 text-xs disabled:cursor-not-allowed disabled:opacity-60'

export function SendReportCardPage() {
  const [options, setOptions] = useState<ReportCardSelectionOptions | null>(
    null,
  )
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [courseId, setCourseId] = useState('')
  const [className, setClassName] = useState('')
  const [reportCardId, setReportCardId] = useState('')
  const [ddd, setDdd] = useState('')
  const [localPhone, setLocalPhone] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [feedback, setFeedback] = useState<Feedback | null>(null)

  useEffect(() => {
    let active = true
    getReportCardSelectionOptions()
      .then((result) => {
        if (active) setOptions(result)
      })
      .catch((failure: unknown) => {
        if (!active) return
        setLoadError(reportCardOptionsErrorMessage(failure))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    if (!feedback) return
    const timeout = window.setTimeout(() => setFeedback(null), 5000)
    return () => window.clearTimeout(timeout)
  }, [feedback])

  const selectedCourse = options?.courses.find(
    (course) => String(course.course_id) === courseId,
  )
  const selectedClass = selectedCourse?.classes.find(
    (classOption) => classOption.class_name === className,
  )
  const hasReportCard = Boolean(reportCardId)
  const canSend = validResponsiblePhone(ddd, localPhone)
  const phoneError = phoneValidationMessage(ddd, localPhone)

  function clearForm() {
    setCourseId('')
    setClassName('')
    setReportCardId('')
    setLocalPhone('')
    setFeedback(null)
  }

  async function submit(phone: string) {
    if (!reportCardId || submitting) return
    setSubmitting(true)
    setFeedback(null)
    try {
      await sendReportCard(Number(reportCardId), phone)
      clearForm()
      setFeedback({
        variant: 'success',
        message: 'O WhatsApp aceitou o envio do boletim.',
      })
    } catch (failure) {
      setFeedback({
        variant: 'error',
        message: sendErrorMessage(failure),
      })
    } finally {
      setSubmitting(false)
    }
  }

  function send() {
    if (!canSend) return
    void submit(responsiblePhone(ddd, localPhone))
  }

  return (
    <div className="mx-auto max-w-180">
      <div className="mb-7">
        <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
          ENVIO POR WHATSAPP
        </span>
        <h1 className="text-boletim-navy my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] max-[620px]:text-[25px]">
          Formulário de envio de boletins
        </h1>
        <p className="text-boletim-muted m-0 text-[13px] leading-[1.65]">
          Selecione um boletim do período corrente e informe o WhatsApp do
          destinatário.
        </p>
      </div>

      {loadError && (
        <FeedbackMessage variant="error" className="mb-4">
          {loadError}
        </FeedbackMessage>
      )}
      {feedback && (
        <FeedbackMessage variant={feedback.variant} className="mb-4">
          {feedback.message}
        </FeedbackMessage>
      )}

      <section className="border-boletim-border rounded-[11px] border bg-white p-6 shadow-[0_2px_6px_#23394a08] max-[620px]:p-4">
        {options && (
          <p className="text-boletim-muted mt-0 mb-5 text-xs">
            Período corrente: {options.academic_year} / {options.academic_term}
          </p>
        )}
        <div className="grid gap-4">
          <label className="text-boletim-text flex flex-col gap-[7px] text-xs font-semibold">
            Curso
            <select
              aria-label="Curso"
              className={selectClass}
              value={courseId}
              disabled={
                loading || Boolean(loadError) || !options?.courses.length
              }
              onChange={(event) => {
                setCourseId(event.target.value)
                setClassName('')
                setReportCardId('')
                setFeedback(null)
              }}
            >
              <option value="">-</option>
              {options?.courses.map((course) => (
                <option key={course.course_id} value={course.course_id}>
                  {course.course_name}
                </option>
              ))}
            </select>
          </label>
          <label className="text-boletim-text flex flex-col gap-[7px] text-xs font-semibold">
            Turma
            <select
              aria-label="Turma"
              className={selectClass}
              value={className}
              disabled={
                loading || Boolean(loadError) || !selectedCourse?.classes.length
              }
              onChange={(event) => {
                setClassName(event.target.value)
                setReportCardId('')
                setFeedback(null)
              }}
            >
              <option value="">-</option>
              {selectedCourse?.classes.map((classOption) => (
                <option
                  key={classOption.class_name}
                  value={classOption.class_name}
                >
                  {classOption.class_name}
                </option>
              ))}
            </select>
          </label>
          <label className="text-boletim-text flex flex-col gap-[7px] text-xs font-semibold">
            Aluno
            <select
              aria-label="Aluno"
              className={selectClass}
              value={reportCardId}
              disabled={
                loading || Boolean(loadError) || !selectedClass?.students.length
              }
              onChange={(event) => {
                setReportCardId(event.target.value)
                setFeedback(null)
              }}
            >
              <option value="">-</option>
              {selectedClass?.students.map((student) => (
                <option
                  key={student.report_card_id}
                  value={student.report_card_id}
                >
                  {student.student_name}
                </option>
              ))}
            </select>
          </label>
        </div>

        <fieldset className="mt-6 border-0 p-0">
          <legend className="text-boletim-text mb-2 text-xs font-semibold">
            Telefone do responsável
          </legend>
          <div className="grid grid-cols-[110px_1fr] gap-3 max-[420px]:grid-cols-[84px_1fr]">
            <label className="text-boletim-muted flex flex-col gap-[6px] text-[10px]">
              DDD
              <input
                aria-label="DDD"
                autoComplete="tel-area-code"
                className={selectClass}
                inputMode="numeric"
                maxLength={2}
                value={ddd}
                aria-describedby="responsible-phone-help"
                onChange={(event) => {
                  setDdd(normalizeDdd(event.target.value))
                  setFeedback(null)
                }}
              />
            </label>
            <label className="text-boletim-muted flex flex-col gap-[6px] text-[10px]">
              Número de telefone
              <input
                aria-label="Número de telefone"
                autoComplete="tel-national"
                className={selectClass}
                inputMode="numeric"
                maxLength={9}
                value={localPhone}
                aria-describedby="responsible-phone-help"
                onChange={(event) => {
                  setLocalPhone(normalizeLocalPhone(event.target.value))
                  setFeedback(null)
                }}
              />
            </label>
          </div>
          <p
            className="text-boletim-muted mt-2 mb-0 text-[10px]"
            id="responsible-phone-help"
          >
            Informe um DDD válido e um telefone fixo de 8 dígitos (iniciado por
            2–5) ou celular de 9 dígitos (iniciado por 9).
          </p>
          {phoneError && localPhone.length >= 8 && (
            <p className="mt-2 mb-0 text-[11px] text-[#a43e3e]" role="alert">
              {phoneError}
            </p>
          )}
        </fieldset>

        <div className="mt-6 flex flex-wrap gap-2">
          <Button
            disabled={!hasReportCard || !canSend || submitting}
            onClick={send}
            title={phoneError || undefined}
          >
            Enviar
          </Button>
          <Button variant="secondary" onClick={clearForm} disabled={submitting}>
            Limpar
          </Button>
        </div>
      </section>
    </div>
  )
}

function sendErrorMessage(error: unknown): string {
  const message = errorMessage(error, 'Não foi possível enviar o boletim.')
  if (message === 'Ocorreu um erro inesperado. Tente novamente mais tarde.') {
    return 'O WhatsApp não confirmou o envio. Confira a conversa com o destinatário antes de tentar novamente para evitar envio duplicado.'
  }
  return message
}
