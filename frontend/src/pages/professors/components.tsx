import type { SubmitEvent } from 'react'
import { KeyRound, Search, UserRoundPen, UsersRound } from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { FieldError } from '@components/FieldError'
import { TextInput } from '@components/TextInput'
import type { Professor, ProfessorDraft } from '@pages/professors/types'
import { nationalPhoneDigits } from '@utils/phoneUtils'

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
  return (
    <section className="border-boletim-border mb-[18px] rounded-[11px] border bg-white p-[25px] shadow-[0_2px_6px_#23394a08] max-[620px]:p-[18px]">
      <div className="mb-[21px] flex items-center gap-3">
        <span className="grid size-[37px] place-items-center rounded-[9px] bg-[#eaf1f7] text-[#315c7b]">
          <UserRoundPen size={19} />
        </span>
        <div>
          <h2>Novo Professor</h2>
          <p className="text-boletim-muted m-0 text-[11px]">
            A senha inicial deverá ser alterada no primeiro acesso.
          </p>
        </div>
      </div>
      <form className="flex flex-col gap-4" onSubmit={onSubmit} noValidate>
        <div className="grid grid-cols-2 gap-x-[18px] gap-y-[15px] max-[620px]:grid-cols-1">
          <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
            Nome completo
            <TextInput
              value={draft.display_name}
              onChange={(event) =>
                onDraftChange({ ...draft, display_name: event.target.value })
              }
              aria-invalid={Boolean(fieldErrors.display_name)}
              aria-describedby={
                fieldErrors.display_name ? 'professor-name-error' : undefined
              }
              maxLength={200}
              required
            />
            {fieldErrors.display_name && (
              <FieldError id="professor-name-error">
                {fieldErrors.display_name}
              </FieldError>
            )}
          </label>
          <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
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
              maxLength={150}
              required
            />
            {fieldErrors.username && (
              <FieldError id="professor-username-error">
                {fieldErrors.username}
              </FieldError>
            )}
          </label>
          <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
            WhatsApp (DDD + número)
            <TextInput
              inputMode="numeric"
              placeholder="31999990000"
              value={draft.whatsapp_number}
              onChange={(event) =>
                onDraftChange({
                  ...draft,
                  whatsapp_number: nationalPhoneDigits(
                    event.target.value,
                  ).slice(0, 11),
                })
              }
              aria-invalid={Boolean(fieldErrors.whatsapp_number)}
              aria-describedby={
                fieldErrors.whatsapp_number
                  ? 'professor-phone-error'
                  : 'professor-phone-help'
              }
              maxLength={11}
              required
            />
            {fieldErrors.whatsapp_number ? (
              <FieldError id="professor-phone-error">
                {fieldErrors.whatsapp_number}
              </FieldError>
            ) : (
              <small
                id="professor-phone-help"
                className="text-[10px] font-normal text-[#81909b]"
              >
                Digite somente 10 ou 11 números.
              </small>
            )}
          </label>
          <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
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
    <section className="border-boletim-border overflow-hidden rounded-[11px] border bg-white shadow-[0_2px_6px_#23394a08]">
      <div className="border-boletim-border flex items-center justify-between gap-[15px] border-b px-[22px] py-5 max-[620px]:flex-col max-[620px]:items-start">
        <div className="flex items-center gap-[10px]">
          <h2 className="text-boletim-navy m-0 text-[15px]">
            Equipe cadastrada
          </h2>
          <span className="rounded-[20px] bg-[#eef2f5] px-2 py-[3px] text-[10px] font-bold text-[#5e6f7e]">
            {professors.length}
          </span>
        </div>
        <label className="flex h-9 min-w-[min(290px,50%)] items-center gap-2 rounded-md border border-[#dfe5e9] px-[10px] text-[#85919b] max-[620px]:w-full">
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
                <th className="h-10 bg-[#fafbfc] px-4 text-[9px] font-bold tracking-[0.7px] text-[#87939d] first:pl-[22px]">
                  PROFESSOR
                </th>
                <th className="h-10 bg-[#fafbfc] px-4 text-[9px] font-bold tracking-[0.7px] text-[#87939d]">
                  USUÁRIO
                </th>
                <th className="h-10 bg-[#fafbfc] px-4 text-[9px] font-bold tracking-[0.7px] text-[#87939d]">
                  WHATSAPP
                </th>
                <th className="h-10 bg-[#fafbfc] px-4 text-[9px] font-bold tracking-[0.7px] text-[#87939d]">
                  STATUS
                </th>
                <th
                  className="h-10 bg-[#fafbfc] px-4 text-[9px] font-bold tracking-[0.7px] text-[#87939d]"
                  aria-label="Ações"
                />
              </tr>
            </thead>
            <tbody>
              {visibleProfessors.map((professor) => (
                <tr key={professor.id}>
                  <td className="h-[59px] border-t border-[#edf0f2] px-4 text-[11px] text-[#536372] first:pl-[22px]">
                    <span className="flex items-center gap-[9px] font-semibold text-[#344657]">
                      <span className="grid size-7 place-items-center rounded-full bg-[#eaf0f4] text-[11px] text-[#486779]">
                        {(professor.display_name || professor.username)
                          .slice(0, 1)
                          .toUpperCase()}
                      </span>
                      {professor.display_name || '—'}
                    </span>
                  </td>
                  <td className="h-[59px] border-t border-[#edf0f2] px-4 text-[11px] text-[#536372]">
                    {professor.username}
                  </td>
                  <td className="h-[59px] border-t border-[#edf0f2] px-4 text-[11px] text-[#536372]">
                    {professor.whatsapp_number}
                  </td>
                  <td className="h-[59px] border-t border-[#edf0f2] px-4 text-[11px] text-[#536372]">
                    <span
                      className={`rounded-[20px] px-2 py-1 text-[10px] ${
                        professor.is_active
                          ? `bg-[#e8f5ed] text-[#318258]`
                          : `bg-[#f1f2f3] text-[#77818a]`
                      }`}
                    >
                      {professor.is_active ? 'Ativo' : 'Inativo'}
                    </span>
                  </td>
                  <td className="h-[59px] border-t border-[#edf0f2] px-4 text-[11px] text-[#536372]">
                    <div className="flex items-center justify-end gap-[5px]">
                      <button
                        className="hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent p-[6px] text-[10px] text-[#73818c] hover:bg-[#f0f4f6]"
                        title="Redefinir senha temporária"
                        aria-label={`Redefinir senha de ${professor.username}`}
                        onClick={() => onResetPassword(professor)}
                      >
                        <KeyRound size={16} />
                      </button>
                      <button
                        className="hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent p-[6px] text-[10px] text-[#73818c] hover:bg-[#f0f4f6]"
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
        <div className="flex min-h-[150px] flex-col items-center justify-center gap-2 text-[#96a1aa]">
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
