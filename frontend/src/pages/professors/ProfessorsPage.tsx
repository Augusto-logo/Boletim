import { useEffect, useState, type SubmitEvent } from 'react'
import { Plus } from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { ProfessorForm, ProfessorsTable } from '@pages/professors/components'
import {
  createProfessor,
  getProfessors,
  resetProfessorPassword,
  updateProfessorStatus,
} from '@pages/professors/services'
import type { Professor, ProfessorDraft } from '@pages/professors/types'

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
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const load = async () => {
    setProfessors(await getProfessors())
  }
  useEffect(() => {
    getProfessors()
      .then(setProfessors)
      .catch(() => setError('Não foi possível carregar Professores.'))
  }, [])

  async function create(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setMessage('')
    try {
      await createProfessor(draft)
      setDraft(emptyDraft)
      setShowForm(false)
      setMessage(
        'Professor cadastrado. Compartilhe a senha temporária por um canal seguro.',
      )
      await load()
    } catch (failure) {
      setError(
        failure instanceof Error
          ? failure.message
          : 'Não foi possível cadastrar o Professor.',
      )
    } finally {
      setBusy(false)
    }
  }

  async function toggle(professor: Professor) {
    setError('')
    setMessage('')
    try {
      await updateProfessorStatus(professor)
      await load()
    } catch (failure) {
      setError(
        failure instanceof Error
          ? failure.message
          : 'Não foi possível atualizar o Professor.',
      )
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
      setError(
        failure instanceof Error
          ? failure.message
          : 'Não foi possível redefinir a senha.',
      )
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
          <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
            EQUIPE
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
          onClick={() => {
            setShowForm(!showForm)
            setError('')
          }}
        >
          <Plus size={17} /> Cadastrar Professor
        </Button>
      </div>
      {showForm && (
        <ProfessorForm
          draft={draft}
          error={error}
          busy={busy}
          onDraftChange={setDraft}
          onSubmit={create}
          onCancel={() => setShowForm(false)}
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
