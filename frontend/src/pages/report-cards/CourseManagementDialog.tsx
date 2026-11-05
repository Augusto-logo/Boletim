import { useEffect, useRef, useState, type SubmitEvent } from 'react'
import { BookOpen, Pencil, Plus, Trash2 } from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { TextInput } from '@components/TextInput'
import { errorMessage, fieldErrors } from '@utils/errors'
import {
  createCourse,
  deleteCourse,
  getCourses,
  updateCourse,
} from './services'
import type { Course, CourseDeletionResult, ReportCardBatch } from './types'

type CourseManagementDialogProps = {
  batches: ReportCardBatch[]
  batchSummaryReady: boolean
  onClose: () => void
  onChanged: () => Promise<void>
}

type Feedback = {
  variant: 'success' | 'error'
  text: string
}

function quantity(count: number, singular: string, plural: string): string {
  return `${count} ${count === 1 ? singular : plural}`
}

function deletionMessage(result: CourseDeletionResult): Feedback {
  const removed = `${quantity(result.deleted_batch_count, 'lote', 'lotes')} e ${quantity(result.deleted_report_card_count, 'boletim', 'boletins')}`
  const files = `${result.deleted_file_count} PDFs removidos`
  const missing = result.missing_file_count
    ? `; ${result.missing_file_count} PDFs já não estavam presentes`
    : ''

  if (result.deleted) {
    return {
      variant: 'success',
      text: `Curso ${result.course_name} excluído: ${removed}, ${files}${missing}.`,
    }
  }

  const remaining = `${quantity(result.remaining_batch_count, 'lote', 'lotes')}, ${quantity(result.remaining_report_card_count, 'boletim', 'boletins')} e ${quantity(result.remaining_assignment_count, 'vínculo', 'vínculos')} com Professores permanecem.`
  const errors = result.errors.length ? ` ${result.errors.join(' ')}` : ''
  const missingNotice = result.missing_file_count
    ? ` ${result.missing_file_count} PDFs já não estavam presentes.`
    : ''
  return {
    variant: 'error',
    text: `Exclusão parcial de ${result.course_name}: ${removed} removidos e ${result.deleted_file_count} PDFs removidos; ${remaining}${missingNotice}${errors}`,
  }
}

export function CourseManagementDialog({
  batches,
  batchSummaryReady,
  onClose,
  onChanged,
}: CourseManagementDialogProps) {
  const [courses, setCourses] = useState<Course[]>([])
  const [loading, setLoading] = useState(true)
  const [newName, setNewName] = useState('')
  const [editingCourseId, setEditingCourseId] = useState<number | null>(null)
  const [editingName, setEditingName] = useState('')
  const [nameError, setNameError] = useState('')
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState<Feedback | null>(null)
  const [busy, setBusy] = useState(false)
  const [courseToDelete, setCourseToDelete] = useState<Course | null>(null)
  const dialogRef = useRef<HTMLDialogElement>(null)
  const confirmationDialogRef = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return
    dialog.showModal()
    return () => dialog.close()
  }, [])

  useEffect(() => {
    const dialog = confirmationDialogRef.current
    if (!dialog) return
    if (courseToDelete) dialog.showModal()
    else if (dialog.open) dialog.close()
  }, [courseToDelete])

  useEffect(() => {
    void getCourses()
      .then(setCourses)
      .catch((failure: unknown) =>
        setError(errorMessage(failure, 'Não foi possível carregar os Cursos.')),
      )
      .finally(() => setLoading(false))
  }, [])

  function clearFeedback() {
    setError('')
    setNameError('')
    setFeedback(null)
  }

  function reportFailure(failure: unknown, fallback: string) {
    const errors = fieldErrors(failure)
    setNameError(errors.name ?? '')
    setError(errors.name ? '' : errorMessage(failure, fallback))
    setFeedback(null)
  }

  async function create(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    clearFeedback()
    const name = newName.trim()
    if (!name) {
      setNameError('Informe o nome do Curso.')
      return
    }

    setBusy(true)
    try {
      const course = await createCourse(name)
      setCourses((current) =>
        [...current, course].sort((a, b) =>
          a.name.localeCompare(b.name, 'pt-BR'),
        ),
      )
      setNewName('')
      setFeedback({
        variant: 'success',
        text: `Curso ${course.name} cadastrado.`,
      })
      await onChanged()
    } catch (failure) {
      reportFailure(failure, 'Não foi possível cadastrar o Curso.')
    } finally {
      setBusy(false)
    }
  }

  function beginEdit(course: Course) {
    clearFeedback()
    setEditingCourseId(course.id)
    setEditingName(course.name)
  }

  async function saveEdit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || editingCourseId === null) return
    clearFeedback()
    const name = editingName.trim()
    if (!name) {
      setNameError('Informe o nome do Curso.')
      return
    }

    setBusy(true)
    try {
      const course = await updateCourse(editingCourseId, name)
      setCourses((current) =>
        current
          .map((item) => (item.id === course.id ? course : item))
          .sort((a, b) => a.name.localeCompare(b.name, 'pt-BR')),
      )
      setEditingCourseId(null)
      setEditingName('')
      setFeedback({
        variant: 'success',
        text: `Curso renomeado para ${course.name}.`,
      })
      await onChanged()
    } catch (failure) {
      reportFailure(failure, 'Não foi possível renomear o Curso.')
    } finally {
      setBusy(false)
    }
  }

  function remove(course: Course) {
    if (busy) return
    clearFeedback()
    setCourseToDelete(course)
  }

  async function confirmRemove() {
    const course = courseToDelete
    if (busy || !course) return
    setBusy(true)
    try {
      const result = await deleteCourse(course.id)
      setCourseToDelete(null)
      setFeedback(deletionMessage(result))
      if (result.deleted) {
        setCourses((current) => current.filter((item) => item.id !== course.id))
      } else {
        await reloadCourses()
      }
      await onChanged()
    } catch (failure) {
      setError(errorMessage(failure, 'Não foi possível excluir o Curso.'))
    } finally {
      setBusy(false)
    }
  }

  async function reloadCourses() {
    try {
      setCourses(await getCourses())
    } catch (failure) {
      setError(errorMessage(failure, 'Não foi possível atualizar os Cursos.'))
    }
  }

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="course-management-title"
      aria-describedby="course-management-description"
      onCancel={(event) => {
        event.preventDefault()
        if (!busy) onClose()
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget && !busy) onClose()
      }}
      className="border-boletim-border bg-boletim-surface backdrop:bg-boletim-text/45 m-auto max-h-[calc(100dvh-2rem)] w-[min(680px,calc(100vw-2rem))] overflow-y-auto rounded-[11px] border p-0 shadow-xl"
    >
      <section className="p-[25px] max-[620px]:p-[18px]">
        <div className="mb-[21px] flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="bg-boletim-background text-boletim-navy grid size-[37px] place-items-center rounded-[9px]">
              <BookOpen size={19} />
            </span>
            <div>
              <h2 id="course-management-title">Gerenciar Cursos</h2>
              <p
                id="course-management-description"
                className="text-boletim-muted m-0 text-[11px]"
              >
                Cadastre, renomeie ou exclua Cursos.
              </p>
            </div>
          </div>
          <Button
            variant="secondary"
            type="button"
            disabled={busy}
            onClick={onClose}
            className="hover:bg-boletim-background hover:text-boletim-navy transition-colors"
          >
            Fechar
          </Button>
        </div>

        {error && (
          <FeedbackMessage variant="error" className="mb-3">
            {error}
          </FeedbackMessage>
        )}
        {feedback && (
          <FeedbackMessage variant={feedback.variant} className="mb-3">
            {feedback.text}
          </FeedbackMessage>
        )}

        <form
          className="mb-5 flex items-end gap-2 max-[620px]:flex-col max-[620px]:items-stretch"
          onSubmit={create}
          noValidate
        >
          <label className="text-boletim-text flex flex-1 flex-col gap-[7px] text-[11px] font-semibold">
            Novo Curso
            <TextInput
              autoFocus
              value={newName}
              maxLength={255}
              aria-label="Nome do novo Curso"
              aria-invalid={Boolean(nameError && editingCourseId === null)}
              onChange={(event) => {
                setNewName(event.target.value)
                setNameError('')
              }}
            />
            {nameError && editingCourseId === null && (
              <span className="text-boletim-error text-[10px] font-normal">
                {nameError}
              </span>
            )}
          </label>
          <Button
            disabled={busy}
            className="hover:bg-boletim-navy-dark cursor-pointer transition-colors"
          >
            <Plus size={16} /> Cadastrar
          </Button>
        </form>

        <div className="border-boletim-border overflow-hidden rounded-lg border">
          <div className="border-boletim-border bg-boletim-background text-boletim-muted border-b px-4 py-3 text-[10px] font-bold tracking-[0.6px]">
            CURSOS CADASTRADOS ({courses.length})
          </div>
          {loading ? (
            <p className="text-boletim-muted px-4 py-6 text-center text-xs">
              Carregando Cursos…
            </p>
          ) : courses.length ? (
            <ul className="m-0 list-none p-0">
              {courses.map((course) => (
                <li
                  key={course.id}
                  className="border-boletim-border flex min-h-[55px] items-center justify-between gap-3 border-t px-4 first:border-t-0 max-[620px]:items-start max-[620px]:py-3"
                >
                  {editingCourseId === course.id ? (
                    <form
                      className="flex w-full items-end gap-2 max-[620px]:flex-col max-[620px]:items-stretch"
                      onSubmit={saveEdit}
                      noValidate
                    >
                      <label className="text-boletim-text flex flex-1 flex-col gap-[5px] text-[10px] font-semibold">
                        Nome do Curso
                        <TextInput
                          autoFocus
                          value={editingName}
                          maxLength={255}
                          aria-label={`Renomear Curso ${course.name}`}
                          aria-invalid={Boolean(
                            nameError && editingCourseId === course.id,
                          )}
                          onChange={(event) => {
                            setEditingName(event.target.value)
                            setNameError('')
                          }}
                        />
                        {nameError && (
                          <span className="text-boletim-error text-[10px] font-normal">
                            {nameError}
                          </span>
                        )}
                      </label>
                      <div className="flex gap-2">
                        <Button
                          variant="secondary"
                          type="button"
                          disabled={busy}
                          onClick={() => {
                            setEditingCourseId(null)
                            setNameError('')
                          }}
                        >
                          Cancelar
                        </Button>
                        <Button disabled={busy}>
                          {busy ? 'Salvando…' : 'Salvar'}
                        </Button>
                      </div>
                    </form>
                  ) : (
                    <>
                      <span className="text-boletim-text min-w-0 truncate text-xs font-semibold">
                        {course.name}
                      </span>
                      <div className="flex shrink-0 items-center gap-1">
                        <button
                          type="button"
                          className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent p-[7px]"
                          aria-label={`Renomear Curso ${course.name}`}
                          disabled={busy}
                          onClick={() => beginEdit(course)}
                        >
                          <Pencil size={15} />
                        </button>
                        <button
                          type="button"
                          className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-error cursor-pointer rounded-sm border-0 bg-transparent p-[7px]"
                          aria-label={`Excluir Curso ${course.name}`}
                          disabled={busy}
                          onClick={() => void remove(course)}
                        >
                          {busy ? (
                            <span className="text-[10px]">…</span>
                          ) : (
                            <Trash2 size={15} />
                          )}
                        </button>
                      </div>
                    </>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-boletim-muted px-4 py-6 text-center text-xs">
              Nenhum Curso cadastrado.
            </p>
          )}
        </div>
      </section>
      <dialog
        ref={confirmationDialogRef}
        aria-labelledby="delete-course-title"
        aria-describedby="delete-course-description"
        onCancel={(event) => {
          event.preventDefault()
          if (!busy) setCourseToDelete(null)
        }}
        onClick={(event) => {
          if (event.target === event.currentTarget && !busy) {
            setCourseToDelete(null)
          }
        }}
        className="border-boletim-border bg-boletim-surface backdrop:bg-boletim-text/45 m-auto w-[min(440px,calc(100vw-2rem))] rounded-[11px] border p-0 shadow-xl"
      >
        <section className="p-[25px] max-[620px]:p-[18px]">
          <h2 id="delete-course-title" className="mt-0">
            Excluir Curso?
          </h2>
          {courseToDelete &&
            (() => {
              const relatedBatches = batches.filter(
                (batch) => batch.course === courseToDelete.name,
              )
              const reportCount = relatedBatches.reduce(
                (total, batch) => total + batch.report_count,
                0,
              )
              return (
                <p
                  id="delete-course-description"
                  className="text-boletim-muted text-sm"
                >
                  Tem certeza de que deseja excluir o Curso{' '}
                  <strong className="text-boletim-text">
                    {courseToDelete.name}
                  </strong>
                  ? Esta ação também excluirá{' '}
                  {batchSummaryReady ? (
                    <>
                      <strong className="text-boletim-text">
                        {quantity(relatedBatches.length, 'lote', 'lotes')}
                      </strong>{' '}
                      e{' '}
                      <strong className="text-boletim-text">
                        {quantity(
                          reportCount,
                          'boletim individual',
                          'boletins individuais',
                        )}
                      </strong>
                    </>
                  ) : (
                    'todos os lotes e boletins individuais; não foi possível carregar a contagem atual'
                  )}
                  , os PDFs associados e os vínculos com Professores. Esta ação
                  é permanente.
                </p>
              )
            })()}
          <div className="mt-6 flex justify-end gap-2">
            <Button
              variant="secondary"
              type="button"
              disabled={busy}
              onClick={() => setCourseToDelete(null)}
              className="hover:bg-boletim-background hover:text-boletim-navy cursor-pointer transition-colors"
            >
              Cancelar
            </Button>
            <Button
              type="button"
              disabled={busy}
              onClick={() => void confirmRemove()}
              className="bg-boletim-error cursor-pointer transition-colors hover:bg-[#9f2f2f]"
            >
              {busy ? 'Excluindo…' : 'Excluir Curso'}
            </Button>
          </div>
        </section>
      </dialog>
    </dialog>
  )
}
