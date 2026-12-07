import { useEffect, useRef, type SubmitEvent } from 'react'
import {
  KeyRound,
  NotebookPen,
  Search,
  Trash2,
  UserRoundPen,
  UsersRound,
} from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { FieldError } from '@components/FieldError'
import { TextInput } from '@components/TextInput'
import type { UserAccount, UserDraft, UserEditDraft } from '@pages/users/types'

type UserFormProps = {
  draft: UserDraft
  fieldErrors: Record<string, string>
  error: string
  busy: boolean
  onDraftChange: (draft: UserDraft) => void
  onSubmit: (event: SubmitEvent<HTMLFormElement>) => void
  onCancel: () => void
}

export function UserForm({
  draft,
  fieldErrors,
  error,
  busy,
  onDraftChange,
  onSubmit,
  onCancel,
}: UserFormProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return
    dialog.showModal()
    return () => dialog.close()
  }, [])

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="user-form-title"
      aria-describedby="user-form-description"
      onCancel={(event) => {
        event.preventDefault()
        onCancel()
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget) onCancel()
      }}
      className="border-boletim-border bg-boletim-surface backdrop:bg-boletim-text/45 m-auto max-h-[calc(100dvh-2rem)] w-[min(680px,calc(100vw-2rem))] overflow-y-auto rounded-[11px] border p-0 shadow-xl"
    >
      <section className="p-[25px] max-[620px]:p-[18px]">
        <div className="mb-[21px] flex items-center gap-3">
          <span className="bg-boletim-background text-boletim-navy grid size-[37px] place-items-center rounded-[9px]">
            <UserRoundPen size={19} />
          </span>
          <div>
            <h2 id="user-form-title">Novo Usuário</h2>
            <p
              id="user-form-description"
              className="text-boletim-muted m-0 text-[11px]"
            >
              A senha inicial deverá ser alterada no primeiro acesso.
            </p>
          </div>
        </div>
        <form className="flex flex-col gap-4" onSubmit={onSubmit} noValidate>
          <div className="grid grid-cols-2 gap-x-[18px] gap-y-[15px] max-[620px]:grid-cols-1">
            <label className="text-boletim-text flex flex-col gap-[7px] text-[11px] font-semibold">
              Nome completo
              <TextInput
                autoFocus
                value={draft.display_name}
                onChange={(event) =>
                  onDraftChange({ ...draft, display_name: event.target.value })
                }
                aria-invalid={Boolean(fieldErrors.display_name)}
                aria-describedby={
                  fieldErrors.display_name ? 'user-name-error' : undefined
                }
                maxLength={255}
                required
              />
              {fieldErrors.display_name && (
                <FieldError id="user-name-error">
                  {fieldErrors.display_name}
                </FieldError>
              )}
            </label>
            <label className="text-boletim-text flex flex-col gap-[7px] text-[11px] font-semibold">
              Usuário
              <TextInput
                value={draft.username}
                onChange={(event) =>
                  onDraftChange({ ...draft, username: event.target.value })
                }
                aria-invalid={Boolean(fieldErrors.username)}
                aria-describedby={
                  fieldErrors.username ? 'user-username-error' : undefined
                }
                maxLength={100}
                required
              />
              {fieldErrors.username && (
                <FieldError id="user-username-error">
                  {fieldErrors.username}
                </FieldError>
              )}
            </label>
            <label className="text-boletim-text flex flex-col gap-[7px] text-[11px] font-semibold">
              Senha temporária
              <TextInput
                type="password"
                autoComplete="new-password"
                value={draft.password}
                onChange={(event) =>
                  onDraftChange({ ...draft, password: event.target.value })
                }
                aria-invalid={Boolean(fieldErrors.password)}
                aria-describedby={
                  fieldErrors.password ? 'user-password-error' : undefined
                }
                required
              />
              {fieldErrors.password && (
                <FieldError id="user-password-error">
                  {fieldErrors.password}
                </FieldError>
              )}
            </label>
          </div>
          {error && <FeedbackMessage variant="error">{error}</FeedbackMessage>}
          <div className="flex justify-end gap-[9px] pt-1.5">
            <Button variant="secondary" type="button" onClick={onCancel}>
              Cancelar
            </Button>
            <Button disabled={busy}>
              {busy ? 'Salvando…' : 'Cadastrar Usuário'}
            </Button>
          </div>
        </form>
      </section>
    </dialog>
  )
}

type UserEditFormProps = {
  user: UserAccount
  draft: UserEditDraft
  fieldErrors: Record<string, string>
  error: string
  busy: boolean
  onDraftChange: (draft: UserEditDraft) => void
  onSubmit: (event: SubmitEvent<HTMLFormElement>) => void
  onCancel: () => void
}

export function UserEditForm({
  user,
  draft,
  fieldErrors,
  error,
  busy,
  onDraftChange,
  onSubmit,
  onCancel,
}: UserEditFormProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return
    dialog.showModal()
    return () => dialog.close()
  }, [])

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="user-edit-title"
      aria-describedby="user-edit-description"
      onCancel={(event) => {
        event.preventDefault()
        onCancel()
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget) onCancel()
      }}
      className="border-boletim-border bg-boletim-surface backdrop:bg-boletim-text/45 m-auto max-h-[calc(100dvh-2rem)] w-[min(620px,calc(100vw-2rem))] overflow-y-auto rounded-[11px] border p-0 shadow-xl"
    >
      <section className="p-[25px] max-[620px]:p-[18px]">
        <div className="mb-[21px] flex items-center gap-3">
          <span className="bg-boletim-background text-boletim-navy grid size-[37px] place-items-center rounded-[9px]">
            <NotebookPen size={19} />
          </span>
          <div>
            <h2 id="user-edit-title">Editar Usuário</h2>
            <p
              id="user-edit-description"
              className="text-boletim-muted m-0 text-[11px]"
            >
              {user.is_super_user
                ? 'O username do Superusuário não pode ser alterado.'
                : `Atualize os dados de ${user.username}.`}
            </p>
          </div>
        </div>
        <form className="flex flex-col gap-4" onSubmit={onSubmit} noValidate>
          <label className="text-boletim-text flex flex-col gap-[7px] text-[11px] font-semibold">
            Nome completo
            <TextInput
              autoFocus
              value={draft.display_name}
              onChange={(event) =>
                onDraftChange({ ...draft, display_name: event.target.value })
              }
              aria-invalid={Boolean(fieldErrors.display_name)}
              aria-describedby={
                fieldErrors.display_name ? 'user-edit-name-error' : undefined
              }
              maxLength={255}
              required
            />
            {fieldErrors.display_name && (
              <FieldError id="user-edit-name-error">
                {fieldErrors.display_name}
              </FieldError>
            )}
          </label>
          <label className="text-boletim-text flex flex-col gap-[7px] text-[11px] font-semibold">
            Usuário
            <TextInput
              value={draft.username}
              onChange={(event) =>
                onDraftChange({ ...draft, username: event.target.value })
              }
              aria-invalid={Boolean(fieldErrors.username)}
              aria-describedby={
                fieldErrors.username ? 'user-edit-username-error' : undefined
              }
              maxLength={100}
              required
              readOnly={user.is_super_user}
              aria-readonly={user.is_super_user}
            />
            {fieldErrors.username && (
              <FieldError id="user-edit-username-error">
                {fieldErrors.username}
              </FieldError>
            )}
          </label>
          {error && <FeedbackMessage variant="error">{error}</FeedbackMessage>}
          <div className="flex justify-end gap-[9px] pt-1.5">
            <Button variant="secondary" type="button" onClick={onCancel}>
              Cancelar
            </Button>
            <Button disabled={busy}>
              {busy ? 'Salvando…' : 'Salvar alterações'}
            </Button>
          </div>
        </form>
      </section>
    </dialog>
  )
}

type UserDeleteConfirmationProps = {
  user: UserAccount
  error: string
  busy: boolean
  onConfirm: () => void
  onCancel: () => void
}

export function UserDeleteConfirmation({
  user,
  error,
  busy,
  onConfirm,
  onCancel,
}: UserDeleteConfirmationProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return
    dialog.showModal()
    return () => dialog.close()
  }, [])

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="user-delete-title"
      aria-describedby="user-delete-description"
      onCancel={(event) => {
        event.preventDefault()
        onCancel()
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget) onCancel()
      }}
      className="border-boletim-border bg-boletim-surface backdrop:bg-boletim-text/45 m-auto max-h-[calc(100dvh-2rem)] w-[min(520px,calc(100vw-2rem))] overflow-y-auto rounded-[11px] border p-0 shadow-xl"
    >
      <section className="p-[25px] max-[620px]:p-[18px]">
        <div className="mb-4 flex items-center gap-3">
          <span className="grid size-[37px] place-items-center rounded-[9px] bg-red-50 text-red-700">
            <Trash2 size={18} />
          </span>
          <div>
            <h2 id="user-delete-title">Excluir conta permanentemente?</h2>
            <p
              id="user-delete-description"
              className="text-boletim-muted m-0 text-[11px]"
            >
              Esta ação não pode ser desfeita. O username ficará disponível para
              outra conta. Boletins permanecem cadastrados.
            </p>
          </div>
        </div>
        <dl className="bg-boletim-background mb-4 grid gap-3 rounded-md p-4 text-xs">
          <div>
            <dt className="text-boletim-muted text-[10px] font-semibold">
              Usuário
            </dt>
            <dd className="text-boletim-text m-0 mt-1 font-semibold">
              {user.display_name || '—'}
            </dd>
          </div>
          <div>
            <dt className="text-boletim-muted text-[10px] font-semibold">
              Login
            </dt>
            <dd className="text-boletim-text m-0 mt-1">{user.username}</dd>
          </div>
        </dl>
        {error && <FeedbackMessage variant="error">{error}</FeedbackMessage>}
        <div className="flex justify-end gap-[9px] pt-1.5">
          <Button variant="secondary" type="button" onClick={onCancel}>
            Cancelar
          </Button>
          <Button
            type="button"
            disabled={busy}
            className="border-red-700 bg-red-700 hover:bg-red-800"
            onClick={onConfirm}
          >
            {busy ? 'Excluindo…' : 'Excluir conta'}
          </Button>
        </div>
      </section>
    </dialog>
  )
}

type UsersTableProps = {
  users: UserAccount[]
  visibleUsers: UserAccount[]
  search: string
  onSearchChange: (search: string) => void
  onResetPassword: (user: UserAccount) => void
  onToggleStatus: (user: UserAccount) => void
  onEdit: (user: UserAccount) => void
  onDelete: (user: UserAccount) => void
}

export function UsersTable({
  users,
  visibleUsers,
  search,
  onSearchChange,
  onResetPassword,
  onToggleStatus,
  onEdit,
  onDelete,
}: UsersTableProps) {
  return (
    <section className="border-boletim-border bg-boletim-surface overflow-hidden rounded-[11px] border shadow-sm">
      <div className="border-boletim-border flex items-center justify-between gap-[15px] border-b px-[22px] py-5 max-[620px]:flex-col max-[620px]:items-start">
        <div className="flex items-center gap-[10px]">
          <h2 className="text-boletim-navy m-0 text-[15px]">
            Usuários cadastrados
          </h2>
          <span className="bg-boletim-background text-boletim-muted rounded-[20px] px-2 py-[3px] text-[10px] font-bold">
            {users.length}
          </span>
        </div>
        <label className="border-boletim-border text-boletim-muted flex h-9 min-w-[min(290px,50%)] items-center gap-2 rounded-md border px-[10px] max-[620px]:w-full">
          <Search size={16} />
          <input
            className="text-boletim-text w-full min-w-0 border-0 text-[11px] outline-none"
            aria-label="Buscar Usuário"
            placeholder="Buscar por nome ou usuário"
            value={search}
            onChange={(event) => onSearchChange(event.target.value)}
          />
        </label>
      </div>
      {visibleUsers.length ? (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left whitespace-nowrap">
            <thead>
              <tr>
                <th className="bg-boletim-background text-boletim-muted h-10 px-4 text-[9px] font-bold tracking-[0.7px] first:pl-[22px]">
                  USUÁRIO
                </th>
                <th className="bg-boletim-background text-boletim-muted h-10 px-4 text-[9px] font-bold tracking-[0.7px]">
                  LOGIN
                </th>
                <th className="bg-boletim-background text-boletim-muted h-10 px-4 text-[9px] font-bold tracking-[0.7px]">
                  STATUS
                </th>
                <th
                  className="bg-boletim-background text-boletim-muted h-10 px-4 text-[9px] font-bold tracking-[0.7px]"
                  aria-label="Ações"
                />
              </tr>
            </thead>
            <tbody>
              {visibleUsers.map((user) => (
                <tr key={user.id}>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px] first:pl-[22px]">
                    <span className="text-boletim-text flex items-center gap-[9px] font-semibold">
                      <span className="bg-boletim-background text-boletim-navy grid size-7 place-items-center rounded-full text-[11px]">
                        {(user.display_name || user.username)
                          .slice(0, 1)
                          .toUpperCase()}
                      </span>
                      {user.display_name || '—'}
                      {user.is_super_user && (
                        <span className="bg-boletim-teal/10 text-boletim-teal rounded-[20px] px-2 py-[2px] text-[9px] font-bold tracking-[0.5px]">
                          SUPERUSUÁRIO
                        </span>
                      )}
                    </span>
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px]">
                    {user.username}
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px]">
                    <span
                      className={`rounded-[20px] px-2 py-1 text-[10px] ${
                        user.is_active
                          ? `bg-boletim-teal/10 text-boletim-teal`
                          : `bg-boletim-background text-boletim-muted`
                      }`}
                    >
                      {user.is_active ? 'Ativo' : 'Inativo'}
                    </span>
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px]">
                    {user.is_super_user ? (
                      <div className="flex items-center justify-end gap-[5px]">
                        <button
                          type="button"
                          className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent p-[6px] text-[10px]"
                          title="Editar Usuário"
                          aria-label={`Editar Usuário ${user.username}`}
                          onClick={() => onEdit(user)}
                        >
                          <NotebookPen size={16} />
                        </button>
                        <button
                          type="button"
                          className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent p-[6px] text-[10px]"
                          title="Redefinir senha temporária"
                          aria-label={`Redefinir senha de ${user.username}`}
                          onClick={() => onResetPassword(user)}
                        >
                          <KeyRound size={16} />
                        </button>
                      </div>
                    ) : (
                      <div className="flex items-center justify-end gap-[5px]">
                        <button
                          type="button"
                          className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent p-[6px] text-[10px]"
                          title="Editar Usuário"
                          aria-label={`Editar Usuário ${user.username}`}
                          onClick={() => onEdit(user)}
                        >
                          <NotebookPen size={16} />
                        </button>
                        <button
                          type="button"
                          className="text-boletim-muted cursor-pointer rounded-sm border-0 bg-transparent p-[6px] text-[10px] hover:bg-red-50 hover:text-red-700"
                          title="Excluir conta permanentemente"
                          aria-label={`Excluir Usuário ${user.username}`}
                          onClick={() => onDelete(user)}
                        >
                          <Trash2 size={16} />
                        </button>
                        <button
                          type="button"
                          className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent p-[6px] text-[10px]"
                          title="Redefinir senha temporária"
                          aria-label={`Redefinir senha de ${user.username}`}
                          onClick={() => onResetPassword(user)}
                        >
                          <KeyRound size={16} />
                        </button>
                        <button
                          type="button"
                          className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent p-[6px] text-[10px]"
                          onClick={() => onToggleStatus(user)}
                        >
                          {user.is_active ? 'Desativar' : 'Reativar'}
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="text-boletim-muted flex min-h-[150px] flex-col items-center justify-center gap-2">
          <UsersRound size={26} />
          <p className="m-0 text-xs">
            {search
              ? 'Nenhum Usuário encontrado.'
              : 'Nenhum Usuário cadastrado ainda.'}
          </p>
        </div>
      )}
    </section>
  )
}
