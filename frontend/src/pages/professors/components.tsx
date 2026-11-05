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
import type {
  Professor,
  ProfessorCourse,
  ProfessorDraft,
  ProfessorEditDraft,
} from '@pages/professors/types'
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

type ProfessorEditFormProps = {
  professor: Professor
  courses: ProfessorCourse[]
  draft: ProfessorEditDraft
  fieldErrors: Record<string, string>
  error: string
  busy: boolean
  onDraftChange: (draft: ProfessorEditDraft) => void
  onSubmit: (event: SubmitEvent<HTMLFormElement>) => void
  onCancel: () => void
}

export function ProfessorEditForm({
  professor,
  courses,
  draft,
  fieldErrors,
  error,
  busy,
  onDraftChange,
  onSubmit,
  onCancel,
}: ProfessorEditFormProps) {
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
      aria-labelledby="professor-edit-title"
      aria-describedby="professor-edit-description"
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
            <h2 id="professor-edit-title">Editar Professor</h2>
            <p
              id="professor-edit-description"
              className="text-boletim-muted m-0 text-[11px]"
            >
              Atualize os dados e os cursos atribuídos a {professor.username}.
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
                fieldErrors.display_name
                  ? 'professor-edit-name-error'
                  : undefined
              }
              maxLength={255}
              required
            />
            {fieldErrors.display_name && (
              <FieldError id="professor-edit-name-error">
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
                fieldErrors.username
                  ? 'professor-edit-username-error'
                  : undefined
              }
              maxLength={100}
              required
            />
            {fieldErrors.username && (
              <FieldError id="professor-edit-username-error">
                {fieldErrors.username}
              </FieldError>
            )}
          </label>
          <fieldset
            className="border-boletim-border rounded-md border p-3"
            aria-describedby={
              fieldErrors.course_ids ? 'professor-edit-course-error' : undefined
            }
          >
            <legend className="text-boletim-text px-1 text-[11px] font-semibold">
              Cursos atribuídos
            </legend>
            {courses.length ? (
              <div className="flex max-h-48 flex-col gap-2 overflow-y-auto">
                {courses.map((course) => (
                  <label
                    key={course.id}
                    className="text-boletim-text flex items-center gap-2 text-xs font-normal"
                  >
                    <input
                      type="checkbox"
                      checked={draft.course_ids.includes(course.id)}
                      onChange={() => {
                        const nextCourseIds = draft.course_ids.includes(
                          course.id,
                        )
                          ? draft.course_ids.filter((id) => id !== course.id)
                          : [...draft.course_ids, course.id]
                        onDraftChange({ ...draft, course_ids: nextCourseIds })
                      }}
                    />
                    {course.name}
                  </label>
                ))}
              </div>
            ) : (
              <p className="text-boletim-muted m-0 text-[11px]">
                Nenhum curso cadastrado.
              </p>
            )}
            <small className="text-boletim-muted mt-2 block text-[10px] font-normal">
              Um Professor pode ficar sem cursos atribuídos.
            </small>
            {fieldErrors.course_ids && (
              <FieldError id="professor-edit-course-error">
                {fieldErrors.course_ids}
              </FieldError>
            )}
          </fieldset>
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

type ProfessorDeleteConfirmationProps = {
  professor: Professor
  courseNames: string[]
  error: string
  busy: boolean
  onConfirm: () => void
  onCancel: () => void
}

export function ProfessorDeleteConfirmation({
  professor,
  courseNames,
  error,
  busy,
  onConfirm,
  onCancel,
}: ProfessorDeleteConfirmationProps) {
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
      aria-labelledby="professor-delete-title"
      aria-describedby="professor-delete-description"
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
            <h2 id="professor-delete-title">Excluir conta permanentemente?</h2>
            <p
              id="professor-delete-description"
              className="text-boletim-muted m-0 text-[11px]"
            >
              Esta ação não pode ser desfeita. O username ficará disponível para
              outra conta. Cursos e boletins permanecem cadastrados.
            </p>
          </div>
        </div>
        <dl className="bg-boletim-background mb-4 grid gap-3 rounded-md p-4 text-xs">
          <div>
            <dt className="text-boletim-muted text-[10px] font-semibold">
              Professor
            </dt>
            <dd className="text-boletim-text m-0 mt-1 font-semibold">
              {professor.display_name || '—'}
            </dd>
          </div>
          <div>
            <dt className="text-boletim-muted text-[10px] font-semibold">
              Usuário
            </dt>
            <dd className="text-boletim-text m-0 mt-1">{professor.username}</dd>
          </div>
          <div>
            <dt className="text-boletim-muted text-[10px] font-semibold">
              Cursos atribuídos
            </dt>
            {courseNames.length ? (
              <dd className="text-boletim-text m-0 mt-1">
                {courseNames.join(', ')}
              </dd>
            ) : (
              <dd className="text-boletim-muted m-0 mt-1">
                Nenhum curso atribuído.
              </dd>
            )}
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

type ProfessorsTableProps = {
  professors: Professor[]
  visibleProfessors: Professor[]
  search: string
  onSearchChange: (search: string) => void
  onResetPassword: (professor: Professor) => void
  onToggleStatus: (professor: Professor) => void
  onEdit: (professor: Professor) => void
  onDelete: (professor: Professor) => void
}

export function ProfessorsTable({
  professors,
  visibleProfessors,
  search,
  onSearchChange,
  onResetPassword,
  onToggleStatus,
  onEdit,
  onDelete,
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
                        type="button"
                        className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent p-[6px] text-[10px]"
                        title="Editar Professor"
                        aria-label={`Editar Professor ${professor.username}`}
                        onClick={() => onEdit(professor)}
                      >
                        <NotebookPen size={16} />
                      </button>
                      <button
                        type="button"
                        className="text-boletim-muted cursor-pointer rounded-sm border-0 bg-transparent p-[6px] text-[10px] hover:bg-red-50 hover:text-red-700"
                        title="Excluir conta permanentemente"
                        aria-label={`Excluir Professor ${professor.username}`}
                        onClick={() => onDelete(professor)}
                      >
                        <Trash2 size={16} />
                      </button>
                      <button
                        type="button"
                        className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent p-[6px] text-[10px]"
                        title="Redefinir senha temporária"
                        aria-label={`Redefinir senha de ${professor.username}`}
                        onClick={() => onResetPassword(professor)}
                      >
                        <KeyRound size={16} />
                      </button>
                      <button
                        type="button"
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
