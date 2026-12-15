import { useEffect, useMemo, useRef, useState, type SubmitEvent } from 'react'
import { useDropzone, type FileRejection } from 'react-dropzone'
import { isAxiosError } from 'axios'
import { FileText, FileUp } from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { apiProblem, errorMessage } from '@utils/errors'
import { uploadReportCardBatch } from './services'
import type { BatchUploadResult } from './types'

const maxUploadBytes = 20 * 1024 * 1024
const maxSelectionBytes = 200 * 1024 * 1024
const maxFilesPerSelection = 20
const maxConcurrentUploads = 3

type UploadStatus =
  | 'queued'
  | 'sending'
  | 'processing'
  | 'completed'
  | 'duplicate'
  | 'invalid'
  | 'failed'

type UploadItem = {
  id: string
  file: File
  status: UploadStatus
  progress: number
  message: string
  retryable: boolean
}

type FailureOutcome = Pick<UploadItem, 'status' | 'message' | 'retryable'>

const statusLabels: Record<UploadStatus, string> = {
  queued: 'Na fila',
  sending: 'Enviando',
  processing: 'Processando',
  completed: 'Concluído',
  duplicate: 'Duplicado',
  invalid: 'Inválido',
  failed: 'Falhou',
}

const statusStyles: Record<UploadStatus, string> = {
  queued: 'bg-boletim-background text-boletim-muted',
  sending: 'bg-[#eef4ff] text-[#355c9a]',
  processing: 'bg-[#fff7e8] text-[#8a6414]',
  completed: 'bg-[#edf8f1] text-[#2d7752]',
  duplicate: 'bg-[#fff7e8] text-[#8a6414]',
  invalid: 'bg-[#fff0ef] text-[#a43e3e]',
  failed: 'bg-[#fff0ef] text-[#a43e3e]',
}

const finalStatuses: UploadStatus[] = [
  'completed',
  'duplicate',
  'invalid',
  'failed',
]

function isFinalStatus(status: UploadStatus): boolean {
  return finalStatuses.includes(status)
}

function formatBytes(bytes: number): string {
  const megabytes = bytes / (1024 * 1024)
  if (megabytes >= 1) {
    return `${megabytes.toLocaleString('pt-BR', {
      maximumFractionDigits: 1,
    })} MB`
  }
  const kilobytes = bytes / 1024
  return `${kilobytes.toLocaleString('pt-BR', {
    maximumFractionDigits: 0,
  })} KB`
}

function failureStatus(failure: unknown): number | undefined {
  const problem = apiProblem(failure)
  if (problem) return problem.status
  if (isAxiosError(failure)) return failure.response?.status
  return undefined
}

function classifyUploadFailure(failure: unknown): FailureOutcome {
  const problem = apiProblem(failure)
  const status = failureStatus(failure)
  const detail = problem?.detail

  if (status === 409) {
    return {
      status: 'duplicate',
      message: detail ?? 'Uma ou mais turmas deste PDF já foram enviadas.',
      retryable: false,
    }
  }
  if (status === 413) {
    return {
      status: 'invalid',
      message: 'O arquivo excede o limite de 20 MB aceito pelo servidor.',
      retryable: false,
    }
  }
  if (status === 415) {
    return {
      status: 'invalid',
      message: 'O arquivo enviado não é um PDF aceito.',
      retryable: false,
    }
  }
  if (status === 422) {
    return {
      status: 'invalid',
      message:
        detail ??
        'O PDF não pôde ser processado. Verifique o conteúdo e tente novamente.',
      retryable: false,
    }
  }
  if (
    status === 408 ||
    status === 429 ||
    (status !== undefined && status >= 500)
  ) {
    return {
      status: 'failed',
      message: detail
        ? `${detail} Tente novamente.`
        : 'Falha temporária no servidor. Tente novamente.',
      retryable: true,
    }
  }
  if (status !== undefined && status >= 400) {
    return {
      status: 'invalid',
      message: detail ?? 'O servidor recusou o arquivo.',
      retryable: false,
    }
  }
  if (isAxiosError(failure) && !failure.response) {
    return {
      status: 'failed',
      message: 'Falha de conexão com o servidor. Tente novamente.',
      retryable: true,
    }
  }
  return {
    status: 'failed',
    message: errorMessage(
      failure,
      'Não foi possível enviar o lote. Tente novamente.',
    ),
    retryable: true,
  }
}

function uniqueMessages(messages: string[]): string {
  return Array.from(new Set(messages)).join(' ')
}

type ReportCardBatchUploadProps = {
  onUploaded: (result: BatchUploadResult) => void
}

export function ReportCardBatchUpload({
  onUploaded,
}: ReportCardBatchUploadProps) {
  const [showForm, setShowForm] = useState(false)
  const [items, setItems] = useState<UploadItem[]>([])
  const [error, setError] = useState('')
  const [isUploading, setIsUploading] = useState(false)
  const [summaryReady, setSummaryReady] = useState(false)
  const dialogRef = useRef<HTMLDialogElement>(null)
  const itemsRef = useRef<UploadItem[]>([])
  const nextItemId = useRef(0)

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog || !showForm) return
    dialog.showModal()
    return () => dialog.close()
  }, [showForm])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: { 'application/pdf': ['.pdf'] },
    multiple: true,
    disabled: isUploading,
    onDrop: (acceptedFiles, fileRejections) => {
      addFiles(acceptedFiles, fileRejections)
    },
  })

  const totals = useMemo(() => {
    const finished = items.filter((item) => isFinalStatus(item.status)).length
    return {
      finished,
      completed: items.filter((item) => item.status === 'completed').length,
      duplicate: items.filter((item) => item.status === 'duplicate').length,
      invalid: items.filter((item) => item.status === 'invalid').length,
      failed: items.filter((item) => item.status === 'failed').length,
    }
  }, [items])

  function commit(nextItems: UploadItem[]) {
    itemsRef.current = nextItems
    setItems(nextItems)
  }

  function updateItem(id: string, patch: Partial<UploadItem>) {
    commit(
      itemsRef.current.map((item) =>
        item.id === id ? { ...item, ...patch } : item,
      ),
    )
  }

  function resetForm() {
    commit([])
    setError('')
    setIsUploading(false)
    setSummaryReady(false)
  }

  function openForm() {
    resetForm()
    setShowForm(true)
  }

  function closeForm() {
    if (isUploading) return
    setShowForm(false)
    resetForm()
  }

  function addFiles(acceptedFiles: File[], fileRejections: FileRejection[]) {
    if (isUploading) return
    setError('')

    const messages = fileRejections.map(
      (rejection) => `"${rejection.file.name}" não é um PDF válido.`,
    )
    const validFiles: File[] = []

    for (const file of acceptedFiles) {
      if (file.size > maxUploadBytes) {
        messages.push(`"${file.name}" excede o limite de 20 MB.`)
        continue
      }
      if (
        !file.name.toLocaleLowerCase().endsWith('.pdf') ||
        (file.type !== '' && file.type !== 'application/pdf')
      ) {
        messages.push(`"${file.name}" não é um PDF válido.`)
        continue
      }
      validFiles.push(file)
    }

    const availableSlots = maxFilesPerSelection - itemsRef.current.length
    if (validFiles.length > availableSlots) {
      messages.push(
        `Selecione no máximo ${maxFilesPerSelection} PDFs por envio.`,
      )
    }
    const selectedFiles = validFiles.slice(0, Math.max(availableSlots, 0))

    const currentBytes = itemsRef.current.reduce(
      (total, item) => total + item.file.size,
      0,
    )
    const selectedBytes = selectedFiles.reduce(
      (total, file) => total + file.size,
      0,
    )

    if (currentBytes + selectedBytes > maxSelectionBytes) {
      setError(
        uniqueMessages([
          ...messages,
          'A seleção excede o limite de 200 MB por envio.',
        ]),
      )
      return
    }

    const newItems = selectedFiles.map((file) => {
      nextItemId.current += 1
      return {
        id: `${file.name}-${file.size}-${nextItemId.current}`,
        file,
        status: 'queued' as const,
        progress: 0,
        message: 'Aguardando envio.',
        retryable: false,
      }
    })

    commit([...itemsRef.current, ...newItems])
    if (messages.length) setError(uniqueMessages(messages))
  }

  function removeItem(id: string) {
    if (isUploading) return
    commit(itemsRef.current.filter((item) => item.id !== id))
  }

  async function uploadOne(item: UploadItem) {
    updateItem(item.id, {
      status: 'sending',
      progress: 0,
      message: 'Enviando arquivo…',
      retryable: false,
    })
    try {
      const result = await uploadReportCardBatch(item.file, (percent) => {
        updateItem(item.id, {
          status: percent >= 100 ? 'processing' : 'sending',
          progress: percent,
          message:
            percent >= 100
              ? 'Processando o PDF no servidor…'
              : 'Enviando arquivo…',
        })
      })
      updateItem(item.id, {
        status: 'completed',
        progress: 100,
        message: `${result.batches.length} ${result.batches.length === 1 ? 'lote importado' : 'lotes importados'}: ${result.batches.map((batch) => `${batch.class_name} (${batch.report_count} boletins)`).join(', ')}.`,
        retryable: false,
      })
      onUploaded(result)
    } catch (failure) {
      updateItem(item.id, classifyUploadFailure(failure))
    }
  }

  async function runQueue() {
    const queuedItems = itemsRef.current.filter(
      (item) => item.status === 'queued',
    )
    if (!queuedItems.length) return

    setError('')
    setSummaryReady(false)
    setIsUploading(true)

    let cursor = 0
    async function worker() {
      while (cursor < queuedItems.length) {
        const item = queuedItems[cursor]
        cursor += 1
        await uploadOne(item)
      }
    }

    try {
      await Promise.all(
        Array.from(
          { length: Math.min(maxConcurrentUploads, queuedItems.length) },
          () => worker(),
        ),
      )
    } finally {
      setIsUploading(false)
      setSummaryReady(true)
    }
  }

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (isUploading) return
    if (!itemsRef.current.length) {
      setError('Selecione ao menos um PDF para enviar.')
      return
    }
    void runQueue()
  }

  function retryFailures() {
    if (isUploading) return
    const retryableIds = new Set(
      itemsRef.current
        .filter((item) => item.status === 'failed' && item.retryable)
        .map((item) => item.id),
    )
    if (!retryableIds.size) return

    commit(
      itemsRef.current.map((item) =>
        retryableIds.has(item.id)
          ? {
              ...item,
              status: 'queued' as const,
              progress: 0,
              message: 'Aguardando novo envio.',
              retryable: false,
            }
          : item,
      ),
    )
    void runQueue()
  }

  const retryableFailures = items.filter(
    (item) => item.status === 'failed' && item.retryable,
  ).length
  const liveMessage = isUploading
    ? `${totals.finished} de ${items.length} arquivos processados.`
    : summaryReady
      ? `Envio concluído: ${totals.finished} de ${items.length} arquivos processados.`
      : items.length
        ? `${items.length} ${items.length === 1 ? 'arquivo selecionado' : 'arquivos selecionados'}.`
        : ''

  return (
    <>
      <Button
        className="max-[620px]:w-full"
        aria-haspopup="dialog"
        aria-controls="report-card-batch-form-title"
        onClick={openForm}
      >
        <FileUp size={17} /> Enviar lotes
      </Button>
      {showForm && (
        <dialog
          ref={dialogRef}
          aria-labelledby="report-card-batch-form-title"
          aria-describedby="report-card-batch-form-description"
          onCancel={(event) => {
            event.preventDefault()
            closeForm()
          }}
          onClick={(event) => {
            if (event.target === event.currentTarget) closeForm()
          }}
          className="border-boletim-border bg-boletim-surface backdrop:bg-boletim-text/45 m-auto max-h-[calc(100dvh-2rem)] w-[min(640px,calc(100vw-2rem))] overflow-y-auto rounded-[11px] border p-0 shadow-xl"
        >
          <section className="p-[25px] max-[620px]:p-[18px]">
            <div className="mb-[21px] flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <span className="bg-boletim-background text-boletim-navy grid size-[37px] place-items-center rounded-[9px]">
                  <FileUp size={19} />
                </span>
                <div>
                  <h2 id="report-card-batch-form-title">
                    Enviar lotes de boletins
                  </h2>
                  <p
                    id="report-card-batch-form-description"
                    className="text-boletim-muted m-0 text-[11px]"
                  >
                    O sistema identifica o curso, a turma e o período pelo PDF.
                  </p>
                </div>
              </div>
              <Button
                variant="secondary"
                type="button"
                disabled={isUploading}
                onClick={closeForm}
                className="hover:bg-boletim-background hover:text-boletim-navy transition-colors"
              >
                Fechar
              </Button>
            </div>

            <form className="flex flex-col gap-4" onSubmit={submit} noValidate>
              {!summaryReady && (
                <div
                  {...getRootProps({
                    role: 'button',
                    'aria-label': 'Selecionar PDFs para envio',
                    className: `border-boletim-border bg-boletim-background flex flex-col items-center gap-2 rounded-lg border border-dashed px-4 py-6 text-center transition-colors ${
                      isUploading
                        ? 'cursor-not-allowed opacity-60'
                        : 'hover:border-boletim-teal cursor-pointer'
                    } ${isDragActive ? 'border-boletim-teal bg-[#eaf6f4]' : ''}`,
                  })}
                >
                  <input
                    {...getInputProps({
                      'aria-label': 'Arquivos PDF para envio',
                    })}
                  />
                  <FileUp size={22} className="text-boletim-teal" />
                  <span className="text-boletim-text text-xs font-semibold">
                    {isDragActive
                      ? 'Solte os PDFs aqui'
                      : 'Arraste PDFs ou clique para selecionar'}
                  </span>
                  <span className="text-boletim-muted text-[10px]">
                    Até 20 arquivos, 20 MB por arquivo e 200 MB no total.
                  </span>
                </div>
              )}

              {error && (
                <FeedbackMessage variant="error">{error}</FeedbackMessage>
              )}

              {items.length > 0 && (
                <ul
                  aria-label="Arquivos selecionados"
                  className="border-boletim-border divide-boletim-border m-0 list-none divide-y overflow-hidden rounded-lg border p-0"
                >
                  {items.map((item) => (
                    <li key={item.id} className="px-4 py-3">
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex min-w-0 items-start gap-2">
                          <FileText
                            size={16}
                            className="text-boletim-muted mt-0.5 shrink-0"
                          />
                          <div className="min-w-0">
                            <p className="text-boletim-text m-0 text-[11px] font-semibold break-all">
                              {item.file.name}
                            </p>
                            <p className="text-boletim-muted m-0 text-[10px]">
                              {formatBytes(item.file.size)}
                            </p>
                          </div>
                        </div>
                        <div className="flex shrink-0 items-center gap-2">
                          <span
                            className={`rounded-full px-2 py-0.5 text-[9px] font-bold tracking-[0.4px] uppercase ${statusStyles[item.status]}`}
                          >
                            {statusLabels[item.status]}
                          </span>
                          {!isUploading &&
                            !summaryReady &&
                            item.status === 'queued' && (
                              <Button
                                variant="secondary"
                                type="button"
                                onClick={() => removeItem(item.id)}
                                aria-label={`Remover ${item.file.name}`}
                                className="px-2 py-1 text-[9px]"
                              >
                                Remover
                              </Button>
                            )}
                        </div>
                      </div>
                      <progress
                        value={item.progress}
                        max={100}
                        aria-label={`Progresso de ${item.file.name}`}
                        className="accent-boletim-teal mt-2 h-1.5 w-full"
                      />
                      <p
                        className={`m-0 mt-1 text-[10px] ${
                          item.status === 'failed' ||
                          item.status === 'invalid' ||
                          item.status === 'duplicate'
                            ? 'text-boletim-error'
                            : 'text-boletim-muted'
                        }`}
                      >
                        {item.message}
                      </p>
                    </li>
                  ))}
                </ul>
              )}

              <p
                aria-live="polite"
                className="text-boletim-muted m-0 text-[10px]"
              >
                {liveMessage}
              </p>

              {summaryReady && (
                <section
                  aria-labelledby="report-card-batch-summary-title"
                  className="border-boletim-border bg-boletim-background rounded-lg border p-4"
                >
                  <h3
                    id="report-card-batch-summary-title"
                    className="mt-0 mb-2"
                  >
                    Resumo do envio
                  </h3>
                  <ul className="text-boletim-text m-0 list-none space-y-1 p-0 text-[11px]">
                    <li>Concluídos: {totals.completed}</li>
                    <li>Duplicados: {totals.duplicate}</li>
                    <li>Inválidos: {totals.invalid}</li>
                    <li>Falhas: {totals.failed}</li>
                  </ul>
                </section>
              )}

              <div className="flex flex-wrap justify-end gap-[9px] pt-1.5">
                {summaryReady ? (
                  <>
                    <Button
                      variant="secondary"
                      type="button"
                      onClick={resetForm}
                    >
                      Novo envio
                    </Button>
                    {retryableFailures > 0 && (
                      <Button type="button" onClick={retryFailures}>
                        Tentar novamente falhas
                      </Button>
                    )}
                    <Button type="button" onClick={closeForm}>
                      Fechar
                    </Button>
                  </>
                ) : (
                  <>
                    <Button
                      variant="secondary"
                      type="button"
                      disabled={isUploading}
                      onClick={closeForm}
                    >
                      Cancelar
                    </Button>
                    <Button disabled={isUploading || !items.length}>
                      {isUploading
                        ? 'Enviando…'
                        : `Enviar ${items.length} ${items.length === 1 ? 'lote' : 'lotes'}`}
                    </Button>
                  </>
                )}
              </div>
            </form>
          </section>
        </dialog>
      )}
    </>
  )
}
