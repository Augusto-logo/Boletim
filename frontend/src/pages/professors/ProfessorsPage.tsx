import { useEffect, useState, type SubmitEvent } from 'react'
import { Plus } from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { ProfessorForm, ProfessorsTable } from '@pages/professors/components'
import {
  createProfessor,
  getProfessors,
  resetProfessorPassword,
  updateProfessor,
} from '@pages/professors/services'
import type { Professor, ProfessorDraft } from '@pages/professors/types'
import {
  professorFieldErrors,
  professorUpdatePayload,
  validateProfessorDraft,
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

export function ProfessorsPage() {
  const [professors, setProfessors] = useState<Professor[]>([])
  const [search, setSearch] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [draft, setDraft] = useState(emptyDraft)
  const [createErrors, setCreateErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const load = async () => {
    setProfessors(await getProfessors())
  }
  useEffect(() => {
    getProfessors()
      .then(setProfessors)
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
      {message && (
        <FeedbackMessage variant="success" className="mb-[14px]">
          {message}
        </FeedbackMessage>
      )}
      {error && !showForm && (
        <FeedbackMessage variant="error">{error}</FeedbackMessage>
      )}
      <ProfessorsTable
        professors={professors}
        visibleProfessors={visible}
        search={search}
        onSearchChange={setSearch}
        onResetPassword={(professor) => void resetPassword(professor)}
        onToggleStatus={(professor) => void toggle(professor)}
      />
    </div>
  )
}
