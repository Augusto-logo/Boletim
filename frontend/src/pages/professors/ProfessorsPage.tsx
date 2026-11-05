import { useEffect, useState, type SubmitEvent } from 'react'
import { Plus } from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import {
  ProfessorDeleteConfirmation,
  ProfessorEditForm,
  ProfessorForm,
  ProfessorsTable,
} from '@pages/professors/components'
import {
  createProfessor,
  getCourses,
  getProfessors,
  permanentlyDeleteProfessor,
  resetProfessorPassword,
  updateProfessor,
  updateProfessorDetails,
} from '@pages/professors/services'
import type {
  Professor,
  ProfessorCourse,
  ProfessorDraft,
  ProfessorEditDraft,
} from '@pages/professors/types'
import {
  professorEditPayload,
  professorFieldErrors,
  professorUpdatePayload,
  validateProfessorDraft,
  validateProfessorEditDraft,
} from '@pages/professors/utils'
import {
  errorMessage,
  fieldErrors as getFieldErrors,
  isApiProblem,
} from '@utils/errors'

const emptyDraft: ProfessorDraft = {
  username: '',
  display_name: '',
  whatsapp_number: '',
  password: '',
}

const emptyEditDraft: ProfessorEditDraft = {
  username: '',
  display_name: '',
  course_ids: [],
}

export function ProfessorsPage() {
  const [professors, setProfessors] = useState<Professor[]>([])
  const [courses, setCourses] = useState<ProfessorCourse[]>([])
  const [search, setSearch] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [draft, setDraft] = useState(emptyDraft)
  const [createErrors, setCreateErrors] = useState<Record<string, string>>({})
  const [editing, setEditing] = useState<Professor | null>(null)
  const [editDraft, setEditDraft] = useState(emptyEditDraft)
  const [editErrors, setEditErrors] = useState<Record<string, string>>({})
  const [editError, setEditError] = useState('')
  const [editBusy, setEditBusy] = useState(false)
  const [deleting, setDeleting] = useState<Professor | null>(null)
  const [deleteError, setDeleteError] = useState('')
  const [deleteBusy, setDeleteBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  const load = async () => {
    setProfessors(await getProfessors())
  }

  useEffect(() => {
    Promise.all([getProfessors(), getCourses()])
      .then(([loadedProfessors, loadedCourses]) => {
        setProfessors(loadedProfessors)
        setCourses(loadedCourses)
      })
      .catch((failure: unknown) =>
        setError(
          errorMessage(failure, 'Não foi possível carregar Professores.'),
        ),
      )
  }, [])

  function changeDraft(next: ProfessorDraft) {
    setDraft(next)
    setCreateErrors({})
  }

  function closeForm() {
    setShowForm(false)
    setDraft(emptyDraft)
    setCreateErrors({})
    setError('')
  }

  async function create(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    const validationErrors = validateProfessorDraft(draft)
    if (Object.keys(validationErrors).length) {
      setCreateErrors(validationErrors)
      return
    }
    setBusy(true)
    setError('')
    setMessage('')
    setCreateErrors({})
    try {
      await createProfessor(draft)
      setDraft(emptyDraft)
      setShowForm(false)
      setMessage(
        'Professor cadastrado. Compartilhe a senha temporária por um canal seguro.',
      )
      await load()
    } catch (failure) {
      const errors = professorFieldErrors(getFieldErrors(failure))
      setCreateErrors(errors)
      setError(
        isApiProblem(failure) && Object.keys(errors).length
          ? ''
          : errorMessage(failure, 'Não foi possível cadastrar o Professor.'),
      )
    } finally {
      setBusy(false)
    }
  }

  function openEdit(professor: Professor) {
    setEditing(professor)
    setEditDraft({
      display_name: professor.display_name,
      username: professor.username,
      course_ids: [...professor.course_ids],
    })
    setEditErrors({})
    setEditError('')
    setError('')
  }

  function closeEdit() {
    setEditing(null)
    setEditErrors({})
    setEditError('')
  }

  async function saveEdit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!editing || editBusy) return
    const validationErrors = validateProfessorEditDraft(editDraft)
    if (Object.keys(validationErrors).length) {
      setEditErrors(validationErrors)
      return
    }
    setEditBusy(true)
    setEditError('')
    setEditErrors({})
    setError('')
    setMessage('')
    try {
      await updateProfessorDetails(editing.id, professorEditPayload(editDraft))
      setEditing(null)
      setMessage('Dados do Professor atualizados.')
      try {
        await load()
      } catch (failure) {
        setError(
          errorMessage(
            failure,
            'Dados salvos, mas não foi possível atualizar a lista.',
          ),
        )
      }
    } catch (failure) {
      const errors = professorFieldErrors(getFieldErrors(failure))
      setEditErrors(errors)
      setEditError(
        isApiProblem(failure) && Object.keys(errors).length
          ? ''
          : errorMessage(failure, 'Não foi possível atualizar o Professor.'),
      )
    } finally {
      setEditBusy(false)
    }
  }

  async function toggle(professor: Professor) {
    setError('')
    setMessage('')
    try {
      await updateProfessor(professor.id, professorUpdatePayload(professor))
      await load()
    } catch (failure) {
      setError(errorMessage(failure, 'Não foi possível atualizar o Professor.'))
    }
  }

  function openDelete(professor: Professor) {
    setDeleting(professor)
    setDeleteError('')
    setError('')
    setMessage('')
  }

  function closeDelete() {
    setDeleting(null)
    setDeleteError('')
  }

  async function confirmDelete() {
    if (!deleting || deleteBusy) return
    setDeleteBusy(true)
    setDeleteError('')
    try {
      await permanentlyDeleteProfessor(deleting.id)
      setDeleting(null)
      setMessage('Conta excluída permanentemente. O username está liberado.')
      try {
        await load()
      } catch (failure) {
        setError(
          errorMessage(
            failure,
            'Conta excluída, mas não foi possível atualizar a lista.',
          ),
        )
      }
    } catch (failure) {
      setDeleteError(
        errorMessage(failure, 'Não foi possível excluir a conta do Professor.'),
      )
    } finally {
      setDeleteBusy(false)
    }
  }

  async function resetPassword(professor: Professor) {
    const password = window.prompt(
      `Nova senha temporária para ${professor.display_name || professor.username}:`,
    )
    if (!password) return
    try {
      await resetProfessorPassword(professor.id, password)
      setMessage(
        'Senha temporária redefinida. O Professor deverá alterá-la no próximo acesso.',
      )
    } catch (failure) {
      setError(errorMessage(failure, 'Não foi possível redefinir a senha.'))
    }
  }

  const visible = professors.filter((person) =>
    `${person.display_name} ${person.username}`
      .toLowerCase()
      .includes(search.toLowerCase()),
  )
  const courseById = new Map(courses.map((course) => [course.id, course]))
  const deletionCourseNames = deleting
    ? deleting.course_ids.flatMap((courseId) => {
        const course = courseById.get(courseId)
        return course ? [course.name] : []
      })
    : []

  return (
    <div className="mx-auto max-w-295">
      <div className="mb-7 flex items-end justify-between gap-6 max-[620px]:mb-5 max-[620px]:flex-col max-[620px]:items-start max-[620px]:gap-[13px]">
        <div>
          <span className="text-boletim-muted text-[10px] font-bold tracking-[1.05px]">
            DOCENTES
          </span>
          <h1 className="text-boletim-navy my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] max-[620px]:text-[25px]">
            Professores
          </h1>
          <p className="text-boletim-muted m-0 text-[13px] leading-[1.65]">
            Gerencie o acesso dos Professores à plataforma.
          </p>
        </div>
        <Button
          className="max-[620px]:w-full"
          aria-haspopup="dialog"
          aria-controls="professor-form-title"
          onClick={() => {
            setShowForm(true)
            setCreateErrors({})
            setError('')
          }}
        >
          <Plus size={17} /> Cadastrar Professor
        </Button>
      </div>
      {showForm && (
        <ProfessorForm
          draft={draft}
          fieldErrors={createErrors}
          error={error}
          busy={busy}
          onDraftChange={changeDraft}
          onSubmit={create}
          onCancel={closeForm}
        />
      )}
      {editing && (
        <ProfessorEditForm
          professor={editing}
          courses={courses}
          draft={editDraft}
          fieldErrors={editErrors}
          error={editError}
          busy={editBusy}
          onDraftChange={(nextDraft) => {
            setEditDraft(nextDraft)
            setEditErrors({})
          }}
          onSubmit={saveEdit}
          onCancel={closeEdit}
        />
      )}
      {deleting && (
        <ProfessorDeleteConfirmation
          professor={deleting}
          courseNames={deletionCourseNames}
          error={deleteError}
          busy={deleteBusy}
          onConfirm={() => void confirmDelete()}
          onCancel={closeDelete}
        />
      )}
      {message && (
        <FeedbackMessage variant="success" className="mb-[14px]">
          {message}
        </FeedbackMessage>
      )}
      {error && !showForm && !editing && !deleting && (
        <FeedbackMessage variant="error">{error}</FeedbackMessage>
      )}
      <ProfessorsTable
        professors={professors}
        visibleProfessors={visible}
        search={search}
        onSearchChange={setSearch}
        onResetPassword={(professor) => void resetPassword(professor)}
        onToggleStatus={(professor) => void toggle(professor)}
        onEdit={openEdit}
        onDelete={openDelete}
      />
    </div>
  )
}
