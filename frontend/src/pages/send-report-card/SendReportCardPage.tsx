import { useEffect, useState } from 'react'

import { useAuth } from '@/auth/AuthContext'
import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { errorMessage, reportCardOptionsErrorMessage } from '@utils/errors'
import { phoneDigits } from '@utils/phoneUtils'
import { getReportCardSelectionOptions, sendReportCard } from './services'
import type { ReportCardSelectionOptions } from './types'
import {
  normalizeDdd,
  normalizeLocalPhone,
  responsiblePhone,
  validResponsiblePhone,
} from './utils'

type Feedback = { variant: 'success' | 'error'; message: string }

const selectClass =
  'border-boletim-border bg-boletim-surface text-boletim-text h-10 w-full rounded-md border px-3 text-xs disabled:cursor-not-allowed disabled:opacity-60'

export function SendReportCardPage() {
  const { user } = useAuth()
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
  const canSendToResponsible = validResponsiblePhone(ddd, localPhone)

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
        message: errorMessage(failure, 'Não foi possível enviar o boletim.'),
      })
    } finally {
      setSubmitting(false)
    }
  }

  function sendToSelf() {
    if (!user?.phone_number) {
      setFeedback({
        variant: 'error',
        message:
          'Cadastre um número de WhatsApp no seu perfil para enviar para você.',
      })
      return
    }
    void submit(phoneDigits(user.phone_number))
  }

  function sendToResponsible() {
    if (!canSendToResponsible) return
    void submit(responsiblePhone(ddd, localPhone))
  }

  return (
    <div className="mx-auto max-w-180">
      <div className="mb-7">
        <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
          ENVIO POR WHATSAPP
        </span>
        <h1 className="my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] text-boletim-navy max-[620px]:text-[25px]">
          Formulário de envio de boletins
        </h1>
        <p className="m-0 text-[13px] leading-[1.65] text-boletim-muted">
          Selecione um boletim do período corrente e escolha para quem enviar.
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

      <section className="rounded-[11px] border border-boletim-border bg-white p-6 shadow-[0_2px_6px_#23394a08] max-[620px]:p-4">
        {options && (
          <p className="mt-0 mb-5 text-xs text-boletim-muted">
            Período corrente: {options.academic_year} / {options.academic_term}
          </p>
        )}
        <div className="grid gap-4">
          <label className="flex flex-col gap-[7px] text-xs font-semibold text-boletim-text">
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
          <label className="flex flex-col gap-[7px] text-xs font-semibold text-boletim-text">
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
          <label className="flex flex-col gap-[7px] text-xs font-semibold text-boletim-text">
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
          <legend className="mb-2 text-xs font-semibold text-boletim-text">
            Telefone do responsável
          </legend>
          <div className="grid grid-cols-[110px_1fr] gap-3 max-[420px]:grid-cols-[84px_1fr]">
            <label className="flex flex-col gap-[6px] text-[10px] text-boletim-muted">
              DDD
              <input
                aria-label="DDD"
                autoComplete="tel-area-code"
                className={selectClass}
                inputMode="numeric"
                maxLength={2}
                value={ddd}
                onChange={(event) => setDdd(normalizeDdd(event.target.value))}
              />
            </label>
            <label className="flex flex-col gap-[6px] text-[10px] text-boletim-muted">
              Número de telefone
              <input
                aria-label="Número de telefone"
                autoComplete="tel-national"
                className={selectClass}
                inputMode="numeric"
                maxLength={9}
                value={localPhone}
                onChange={(event) =>
                  setLocalPhone(normalizeLocalPhone(event.target.value))
                }
              />
            </label>
          </div>
          <p className="mt-2 mb-0 text-[10px] text-boletim-muted">
            Informe o DDD e o número local com 8 ou 9 dígitos.
          </p>
        </fieldset>

        <div className="mt-6 flex flex-wrap gap-2">
          <Button disabled={!hasReportCard || submitting} onClick={sendToSelf}>
            Enviar para mim
          </Button>
          <Button
            disabled={!hasReportCard || !canSendToResponsible || submitting}
            onClick={sendToResponsible}
          >
            Enviar para responsável
          </Button>
          <Button variant="secondary" onClick={clearForm} disabled={submitting}>
            Limpar
          </Button>
        </div>
      </section>
    </div>
  )
}
