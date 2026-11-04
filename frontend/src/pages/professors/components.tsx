import { useEffect, useRef, type SubmitEvent } from 'react'
import { KeyRound, Search, UserRoundPen, UsersRound } from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { FieldError } from '@components/FieldError'
import { TextInput } from '@components/TextInput'
import type { Professor, ProfessorDraft } from '@pages/professors/types'
import { formatBrazilPhone } from '@utils/phoneUtils'

type ProfessorFormProps = {
  draft: ProfessorDraft
  fieldErrors: Record<string, string>
  error: string
  busy: boolean
  onDraftChange: (draft: ProfessorDraft) => void
  onSubmit: (event: SubmitEvent<HTMLFormElement>) => void
  onCancel: () => void
}

export function ProfessorForm({
  draft,
  fieldErrors,
  error,
  busy,
  onDraftChange,
  onSubmit,
  onCancel,
}: ProfessorFormProps) {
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
      aria-labelledby="professor-form-title"
      aria-describedby="professor-form-description"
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
            <h2 id="professor-form-title">Novo Professor</h2>
            <p
              id="professor-form-description"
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
                  fieldErrors.display_name ? 'professor-name-error' : undefined
                }
                maxLength={255}
                required
              />
              {fieldErrors.display_name && (
                <FieldError id="professor-name-error">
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
                  fieldErrors.username ? 'professor-username-error' : undefined
                }
                maxLength={100}
                required
              />
              {fieldErrors.username && (
                <FieldError id="professor-username-error">
                  {fieldErrors.username}
                </FieldError>
              )}
            </label>
            <label className="text-boletim-text flex flex-col gap-[7px] text-[11px] font-semibold">
              WhatsApp (DDD + número)
              <TextInput
                type="tel"
                inputMode="numeric"
                autoComplete="tel-national"
                placeholder="(31) 9 9999-0000"
                value={draft.whatsapp_number}
                onChange={(event) =>
                  onDraftChange({
                    ...draft,
                    whatsapp_number: formatBrazilPhone(event.target.value),
                  })
                }
                aria-invalid={Boolean(fieldErrors.whatsapp_number)}
                aria-describedby={
                  fieldErrors.whatsapp_number
                    ? 'professor-phone-error'
                    : 'professor-phone-help'
                }
                maxLength={17}
              />
              {fieldErrors.whatsapp_number ? (
                <FieldError id="professor-phone-error">
                  {fieldErrors.whatsapp_number}
                </FieldError>
              ) : (
                <small
                  id="professor-phone-help"
                  className="text-boletim-muted text-[10px] font-normal"
                >
                  Opcional. Digite DDD e número.
                </small>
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
                  fieldErrors.password ? 'professor-password-error' : undefined
                }
                required
              />
              {fieldErrors.password && (
                <FieldError id="professor-password-error">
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
              {busy ? 'Salvando…' : 'Cadastrar Professor'}
            </Button>
          </div>
        </form>
      </section>
    </dialog>
  )
}

type ProfessorsTableProps = {
  professors: Professor[]
  visibleProfessors: Professor[]
  search: string
  onSearchChange: (search: string) => void
  onResetPassword: (professor: Professor) => void
  onToggleStatus: (professor: Professor) => void
}

export function ProfessorsTable({
  professors,
  visibleProfessors,
  search,
  onSearchChange,
  onResetPassword,
  onToggleStatus,
}: ProfessorsTableProps) {
  return (
    <section className="border-boletim-border bg-boletim-surface overflow-hidden rounded-[11px] border shadow-sm">
      <div className="border-boletim-border flex items-center justify-between gap-[15px] border-b px-[22px] py-5 max-[620px]:flex-col max-[620px]:items-start">
        <div className="flex items-center gap-[10px]">
          <h2 className="text-boletim-navy m-0 text-[15px]">
            Professores cadastrados
          </h2>
          <span className="bg-boletim-background text-boletim-muted rounded-[20px] px-2 py-[3px] text-[10px] font-bold">
            {professors.length}
          </span>
        </div>
        <label className="border-boletim-border text-boletim-muted flex h-9 min-w-[min(290px,50%)] items-center gap-2 rounded-md border px-[10px] max-[620px]:w-full">
          <Search size={16} />
          <input
            className="text-boletim-text w-full min-w-0 border-0 text-[11px] outline-none"
            aria-label="Buscar Professor"
            placeholder="Buscar por nome ou usuário"
            value={search}
            onChange={(event) => onSearchChange(event.target.value)}
          />
        </label>
      </div>
      {visibleProfessors.length ? (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left whitespace-nowrap">
            <thead>
              <tr>
                <th className="bg-boletim-background text-boletim-muted h-10 px-4 text-[9px] font-bold tracking-[0.7px] first:pl-[22px]">
                  PROFESSOR
                </th>
                <th className="bg-boletim-background text-boletim-muted h-10 px-4 text-[9px] font-bold tracking-[0.7px]">
                  USUÁRIO
                </th>
                <th className="bg-boletim-background text-boletim-muted h-10 px-4 text-[9px] font-bold tracking-[0.7px]">
                  WHATSAPP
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
              {visibleProfessors.map((professor) => (
                <tr key={professor.id}>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px] first:pl-[22px]">
                    <span className="text-boletim-text flex items-center gap-[9px] font-semibold">
                      <span className="bg-boletim-background text-boletim-navy grid size-7 place-items-center rounded-full text-[11px]">
                        {(professor.display_name || professor.username)
                          .slice(0, 1)
                          .toUpperCase()}
                      </span>
                      {professor.display_name || '—'}
                    </span>
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px]">
                    {professor.username}
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px]">
                    {professor.whatsapp_number || '—'}
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px]">
                    <span
                      className={`rounded-[20px] px-2 py-1 text-[10px] ${
                        professor.is_active
                          ? `bg-boletim-teal/10 text-boletim-teal`
                          : `bg-boletim-background text-boletim-muted`
                      }`}
                    >
                      {professor.is_active ? 'Ativo' : 'Inativo'}
                    </span>
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px]">
                    <div className="flex items-center justify-end gap-[5px]">
                      <button
                        className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent p-[6px] text-[10px]"
                        title="Redefinir senha temporária"
                        aria-label={`Redefinir senha de ${professor.username}`}
                        onClick={() => onResetPassword(professor)}
                      >
                        <KeyRound size={16} />
                      </button>
                      <button
                        className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent p-[6px] text-[10px]"
                        onClick={() => onToggleStatus(professor)}
                      >
                        {professor.is_active ? 'Desativar' : 'Reativar'}
                      </button>
                    </div>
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
              ? 'Nenhum Professor encontrado.'
              : 'Nenhum Professor cadastrado ainda.'}
          </p>
        </div>
      )}
    </section>
  )
}
