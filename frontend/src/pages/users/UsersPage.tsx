import { useEffect, useState, type SubmitEvent } from 'react'
import { Plus } from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import {
  UserDeleteConfirmation,
  UserEditForm,
  UserForm,
  UsersTable,
} from '@pages/users/components'
import {
  createUser,
  getUsers,
  permanentlyDeleteUser,
  resetUserPassword,
  updateUser,
  updateUserDetails,
} from '@pages/users/services'
import type { UserAccount, UserDraft, UserEditDraft } from '@pages/users/types'
import {
  userEditPayload,
  userFieldErrors,
  userUpdatePayload,
  validateUserDraft,
  validateUserEditDraft,
} from '@pages/users/utils'
import {
  errorMessage,
  fieldErrors as getFieldErrors,
  isApiProblem,
} from '@utils/errors'

const emptyDraft: UserDraft = {
  username: '',
  display_name: '',
  password: '',
}

const emptyEditDraft: UserEditDraft = {
  username: '',
  display_name: '',
}

export function UsersPage() {
  const [users, setUsers] = useState<UserAccount[]>([])
  const [search, setSearch] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [draft, setDraft] = useState(emptyDraft)
  const [createErrors, setCreateErrors] = useState<Record<string, string>>({})
  const [editing, setEditing] = useState<UserAccount | null>(null)
  const [editDraft, setEditDraft] = useState(emptyEditDraft)
  const [editErrors, setEditErrors] = useState<Record<string, string>>({})
  const [editError, setEditError] = useState('')
  const [editBusy, setEditBusy] = useState(false)
  const [deleting, setDeleting] = useState<UserAccount | null>(null)
  const [deleteError, setDeleteError] = useState('')
  const [deleteBusy, setDeleteBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  const load = async () => {
    setUsers(await getUsers())
  }

  useEffect(() => {
    getUsers()
      .then(setUsers)
      .catch((failure: unknown) =>
        setError(errorMessage(failure, 'Não foi possível carregar Usuários.')),
      )
  }, [])

  function changeDraft(next: UserDraft) {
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
    const validationErrors = validateUserDraft(draft)
    if (Object.keys(validationErrors).length) {
      setCreateErrors(validationErrors)
      return
    }
    setBusy(true)
    setError('')
    setMessage('')
    setCreateErrors({})
    try {
      await createUser(draft)
      setDraft(emptyDraft)
      setShowForm(false)
      setMessage(
        'Usuário cadastrado. Compartilhe a senha temporária por um canal seguro.',
      )
      await load()
    } catch (failure) {
      const errors = userFieldErrors(getFieldErrors(failure))
      setCreateErrors(errors)
      setError(
        isApiProblem(failure) && Object.keys(errors).length
          ? ''
          : errorMessage(failure, 'Não foi possível cadastrar o Usuário.'),
      )
    } finally {
      setBusy(false)
    }
  }

  function openEdit(user: UserAccount) {
    setEditing(user)
    setEditDraft({
      display_name: user.display_name,
      username: user.username,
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
    const validationErrors = validateUserEditDraft(editDraft)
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
      await updateUserDetails(editing.id, userEditPayload(editDraft))
      setEditing(null)
      setMessage('Dados do Usuário atualizados.')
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
      const errors = userFieldErrors(getFieldErrors(failure))
      setEditErrors(errors)
      setEditError(
        isApiProblem(failure) && Object.keys(errors).length
          ? ''
          : errorMessage(failure, 'Não foi possível atualizar o Usuário.'),
      )
    } finally {
      setEditBusy(false)
    }
  }

  async function toggle(user: UserAccount) {
    setError('')
    setMessage('')
    try {
      await updateUser(user.id, userUpdatePayload(user))
      await load()
    } catch (failure) {
      setError(errorMessage(failure, 'Não foi possível atualizar o Usuário.'))
    }
  }

  function openDelete(user: UserAccount) {
    setDeleting(user)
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
      await permanentlyDeleteUser(deleting.id)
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
        errorMessage(failure, 'Não foi possível excluir a conta do Usuário.'),
      )
    } finally {
      setDeleteBusy(false)
    }
  }

  async function resetPassword(user: UserAccount) {
    const password = window.prompt(
      `Nova senha temporária para ${user.display_name || user.username}:`,
    )
    if (!password) return
    try {
      await resetUserPassword(user.id, password)
      setMessage(
        'Senha temporária redefinida. O Usuário deverá alterá-la no próximo acesso.',
      )
    } catch (failure) {
      setError(errorMessage(failure, 'Não foi possível redefinir a senha.'))
    }
  }

  const visible = users.filter((person) =>
    `${person.display_name} ${person.username}`
      .toLowerCase()
      .includes(search.toLowerCase()),
  )

  return (
    <div className="mx-auto max-w-295">
      <div className="mb-7 flex items-end justify-between gap-6 max-[620px]:mb-5 max-[620px]:flex-col max-[620px]:items-start max-[620px]:gap-[13px]">
        <div>
          <span className="text-boletim-muted text-[10px] font-bold tracking-[1.05px]">
            GESTÃO DE USUÁRIOS
          </span>
          <h1 className="text-boletim-navy my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] max-[620px]:text-[25px]">
            Usuários
          </h1>
          <p className="text-boletim-muted m-0 text-[13px] leading-[1.65]">
            Gerencie o acesso dos Usuários à plataforma.
          </p>
        </div>
        <Button
          className="max-[620px]:w-full"
          aria-haspopup="dialog"
          aria-controls="user-form-title"
          onClick={() => {
            setShowForm(true)
            setCreateErrors({})
            setError('')
          }}
        >
          <Plus size={17} /> Cadastrar Usuário
        </Button>
      </div>
      {showForm && (
        <UserForm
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
        <UserEditForm
          user={editing}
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
        <UserDeleteConfirmation
          user={deleting}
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
      <UsersTable
        users={users}
        visibleUsers={visible}
        search={search}
        onSearchChange={setSearch}
        onResetPassword={(user) => void resetPassword(user)}
        onToggleStatus={(user) => void toggle(user)}
        onEdit={openEdit}
        onDelete={openDelete}
      />
    </div>
  )
}
