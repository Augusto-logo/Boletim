import { useEffect, useRef, useState, type SubmitEvent } from 'react'
import { FileUp } from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { TextInput } from '@components/TextInput'
import { errorMessage } from '@utils/errors'
import { uploadReportCardBatch } from './services'
import type { ReportCardBatch } from './types'

const maxUploadBytes = 20 * 1024 * 1024

type ReportCardBatchUploadProps = {
  onUploaded: (batch: ReportCardBatch) => void
}

export function ReportCardBatchUpload({
  onUploaded,
}: ReportCardBatchUploadProps) {
  const [showForm, setShowForm] = useState(false)
  const [file, setFile] = useState<File | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [inputKey, setInputKey] = useState(0)
  const dialogRef = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog || !showForm) return
    dialog.showModal()
    return () => dialog.close()
  }, [showForm])

  function closeForm() {
    setShowForm(false)
    setFile(null)
    setError('')
    setInputKey((key) => key + 1)
  }

  async function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    if (busy) return
    if (!file) {
      setError('Selecione o PDF do lote que deseja enviar.')
      return
    }
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('O arquivo enviado deve ser PDF.')
      return
    }
    if (file.size > maxUploadBytes) {
      setError('O PDF excede o limite de 20 MB.')
      return
    }

    setBusy(true)
    try {
      const batch = await uploadReportCardBatch(file)
      closeForm()
      onUploaded(batch)
    } catch (failure) {
      setError(
        errorMessage(failure, 'Não foi possível enviar o lote de boletins.'),
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <Button
        className="max-[620px]:w-full"
        aria-haspopup="dialog"
        aria-controls="report-card-batch-form-title"
        onClick={() => {
          setError('')
          setInputKey((key) => key + 1)
          setShowForm(true)
        }}
      >
        <FileUp size={17} /> Enviar lote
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
          className="border-boletim-border bg-boletim-surface backdrop:bg-boletim-text/45 m-auto max-h-[calc(100dvh-2rem)] w-[min(560px,calc(100vw-2rem))] overflow-y-auto rounded-[11px] border p-0 shadow-xl"
        >
          <section className="p-[25px] max-[620px]:p-[18px]">
            <div className="mb-[21px] flex items-center gap-3">
              <span className="bg-boletim-background text-boletim-navy grid size-[37px] place-items-center rounded-[9px]">
                <FileUp size={19} />
              </span>
              <div>
                <h2 id="report-card-batch-form-title">
                  Enviar lote de boletins
                </h2>
                <p
                  id="report-card-batch-form-description"
                  className="text-boletim-muted m-0 text-[11px]"
                >
                  O sistema identifica o curso, a turma e o período pelo PDF.
                </p>
              </div>
            </div>
            <form className="flex flex-col gap-4" onSubmit={submit} noValidate>
              <label className="text-boletim-text flex flex-col gap-[7px] text-[11px] font-semibold">
                Arquivo PDF (máximo 20 MB)
                <TextInput
                  key={inputKey}
                  autoFocus
                  type="file"
                  accept="application/pdf,.pdf"
                  onChange={(event) => setFile(event.target.files?.[0] ?? null)}
                  aria-label="Arquivo PDF"
                />
              </label>
              {error && (
                <FeedbackMessage variant="error">{error}</FeedbackMessage>
              )}
              <div className="flex justify-end gap-[9px] pt-1.5">
                <Button variant="secondary" type="button" onClick={closeForm}>
                  Cancelar
                </Button>
                <Button disabled={busy}>
                  {busy ? 'Enviando…' : 'Enviar lote'}
                </Button>
              </div>
            </form>
          </section>
        </dialog>
      )}
    </>
  )
}
