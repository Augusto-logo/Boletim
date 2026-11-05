import { useCallback, useEffect, useRef, useState } from 'react'
import { BookOpen } from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { errorMessage } from '@utils/errors'
import { CourseManagementDialog } from './CourseManagementDialog'
import { ReportCardBatchesTable } from './reportCardBatchesTable'
import { ReportCardBatchUpload } from './reportCardBatchUpload'
import { deleteReportCardBatch, getReportCardBatches } from './services'
import type { ReportCardBatch } from './types'

export function ReportCardsPage() {
  const [batches, setBatches] = useState<ReportCardBatch[]>([])
  const [batchSummaryReady, setBatchSummaryReady] = useState(false)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [actionError, setActionError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [showCourseManager, setShowCourseManager] = useState(false)
  const [batchToDelete, setBatchToDelete] = useState<ReportCardBatch | null>(
    null,
  )
  const [deletingBatch, setDeletingBatch] = useState(false)
  const deleteBatchDialogRef = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialog = deleteBatchDialogRef.current
    if (!dialog) return
    if (batchToDelete && !dialog.open) dialog.showModal()
    else if (!batchToDelete && dialog.open) dialog.close()
  }, [batchToDelete])

  const loadBatches = useCallback(async () => {
    setBatchSummaryReady(false)
    setLoadError('')
    try {
      setBatches(await getReportCardBatches())
      setBatchSummaryReady(true)
    } catch (failure) {
      setBatchSummaryReady(false)
      setLoadError(
        errorMessage(
          failure,
          'Não foi possível carregar os lotes de boletins.',
        ),
      )
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadBatches()
  }, [loadBatches])

  function batchUploaded(batch: ReportCardBatch) {
    setActionError('')
    setSuccessMessage(
      `Lote cadastrado: ${batch.report_count} boletins de ${batch.course}, turma ${batch.class_name} — ${batch.academic_year}, período ${batch.academic_term}.`,
    )
    void loadBatches()
  }

  async function confirmBatchDeletion() {
    const batch = batchToDelete
    if (!batch || deletingBatch) return
    setDeletingBatch(true)
    setActionError('')
    setSuccessMessage('')
    try {
      const result = await deleteReportCardBatch(batch.batch_id)
      const removedReports = `${result.deleted_report_card_count} ${result.deleted_report_card_count === 1 ? 'boletim' : 'boletins'}`
      if (result.deleted) {
        const missing = result.missing_file_count
          ? ` ${result.missing_file_count} PDFs já não estavam presentes.`
          : ''
        setSuccessMessage(
          `Lote excluído: ${removedReports} e ${result.deleted_file_count} PDFs removidos.${missing}`,
        )
      } else {
        const details = result.errors.length
          ? ` ${result.errors.join(' ')}`
          : ''
        const missing = result.missing_file_count
          ? ` ${result.missing_file_count} PDFs já não estavam presentes.`
          : ''
        const remainingReports = `${result.remaining_report_card_count} ${result.remaining_report_card_count === 1 ? 'boletim permanece' : 'boletins permanecem'}`
        setActionError(
          `Exclusão parcial: ${removedReports} e ${result.deleted_file_count} PDFs removidos; ${remainingReports} no lote. Tente novamente após corrigir a falha.${missing}${details}`,
        )
      }
      await loadBatches()
    } catch (failure) {
      setActionError(
        errorMessage(failure, 'Não foi possível excluir o lote de boletins.'),
      )
    } finally {
      setDeletingBatch(false)
      setBatchToDelete(null)
    }
  }

  return (
    <div className="mx-auto max-w-295">
      <div className="mb-7 flex items-end justify-between gap-6 max-[620px]:mb-5 max-[620px]:flex-col max-[620px]:items-start max-[620px]:gap-[13px]">
        <div>
          <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
            BOLETINS ESCOLARES
          </span>
          <h1 className="text-boletim-navy my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] max-[620px]:text-[25px]">
            Gerenciar boletins
          </h1>
          <p className="text-boletim-muted m-0 text-[13px] leading-[1.65]">
            Consulte os lotes cadastrados e envie novos boletins.
          </p>
        </div>
        <div className="flex gap-2 max-[620px]:w-full max-[620px]:flex-col">
          <Button
            variant="secondary"
            className="hover:border-boletim-navy hover:bg-boletim-navy cursor-pointer transition-colors hover:text-white max-[620px]:w-full"
            aria-haspopup="dialog"
            aria-controls="course-management-title"
            onClick={() => {
              if (!batchSummaryReady && !loading) void loadBatches()
              setShowCourseManager(true)
            }}
          >
            <BookOpen size={17} /> Gerenciar Cursos
          </Button>
          <ReportCardBatchUpload onUploaded={batchUploaded} />
        </div>
      </div>
      {showCourseManager && (
        <CourseManagementDialog
          batches={batches}
          batchSummaryReady={batchSummaryReady}
          onClose={() => setShowCourseManager(false)}
          onChanged={loadBatches}
        />
      )}
      {loadError && (
        <FeedbackMessage variant="error" className="mb-[14px]">
          {loadError}
        </FeedbackMessage>
      )}
      {successMessage && (
        <FeedbackMessage variant="success" className="mb-[14px]">
          {successMessage}
        </FeedbackMessage>
      )}
      {actionError && (
        <FeedbackMessage variant="error" className="mb-[14px]">
          {actionError}
        </FeedbackMessage>
      )}
      <ReportCardBatchesTable
        batches={batches}
        loading={loading}
        loadFailed={Boolean(loadError)}
        onDeleteBatch={setBatchToDelete}
      />
      <dialog
        ref={deleteBatchDialogRef}
        aria-labelledby="delete-batch-title"
        aria-describedby="delete-batch-description"
        onCancel={(event) => {
          event.preventDefault()
          if (!deletingBatch) setBatchToDelete(null)
        }}
        onClick={(event) => {
          if (event.target === event.currentTarget && !deletingBatch) {
            setBatchToDelete(null)
          }
        }}
        className="border-boletim-border bg-boletim-surface backdrop:bg-boletim-text/45 m-auto w-[min(440px,calc(100vw-2rem))] rounded-[11px] border p-0 shadow-xl"
      >
        <section className="p-[25px] max-[620px]:p-[18px]">
          <h2 id="delete-batch-title" className="mt-0">
            Excluir lote de boletins?
          </h2>
          {batchToDelete && (
            <p
              id="delete-batch-description"
              className="text-boletim-muted text-sm"
            >
              Curso:{' '}
              <strong className="text-boletim-text">
                {batchToDelete.course}
              </strong>
              <br />
              Turma:{' '}
              <strong className="text-boletim-text">
                {batchToDelete.class_name}
              </strong>
              <br />
              Período letivo:{' '}
              <strong className="text-boletim-text">
                {batchToDelete.academic_year} / {batchToDelete.academic_term}
              </strong>
              <br />
              Boletins individuais:{' '}
              <strong className="text-boletim-text">
                {batchToDelete.report_count}
              </strong>
              <br />
              <br />
              Todos os boletins individuais e PDFs associados serão excluídos
              permanentemente.
            </p>
          )}
          <div className="mt-6 flex justify-end gap-2">
            <Button
              variant="secondary"
              type="button"
              disabled={deletingBatch}
              onClick={() => setBatchToDelete(null)}
              className="hover:bg-boletim-background hover:text-boletim-navy transition-colors"
            >
              Cancelar
            </Button>
            <Button
              type="button"
              disabled={deletingBatch}
              onClick={() => void confirmBatchDeletion()}
              className="bg-boletim-error hover:bg-[#9f2f2f]"
            >
              {deletingBatch ? 'Excluindo…' : 'Excluir lote'}
            </Button>
          </div>
        </section>
      </dialog>
    </div>
  )
}
