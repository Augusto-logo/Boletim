import { useEffect, useState, type SubmitEvent } from 'react'
import { ArrowUpRight, FileUp, Search } from 'lucide-react'

import { Button } from '@components/Button'
import { FeedbackMessage } from '@components/FeedbackMessage'
import { TextInput } from '@components/TextInput'
import { errorMessage } from '@utils/errors'
import {
  getCourses,
  getCurrentAcademicPeriod,
  searchReportCards,
  uploadReportCardBatch,
} from './services'
import type { BatchUploadResult, Course, ReportCard } from './types'

const maxUploadBytes = 20 * 1024 * 1024

export function ReportCardsPage() {
  const [courses, setCourses] = useState<Course[]>([])
  const [courseId, setCourseId] = useState('')
  const [className, setClassName] = useState('')
  const [academicYear, setAcademicYear] = useState('')
  const [academicTerm, setAcademicTerm] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [batchResult, setBatchResult] = useState<BatchUploadResult | null>(null)
  const [reports, setReports] = useState<ReportCard[]>([])
  const [hasSearched, setHasSearched] = useState(false)
  const [loadError, setLoadError] = useState('')
  const [searchError, setSearchError] = useState('')
  const [uploadError, setUploadError] = useState('')
  const [busySearching, setBusySearching] = useState(false)
  const [busyUploading, setBusyUploading] = useState(false)
  const [fileInputKey, setFileInputKey] = useState(0)

  useEffect(() => {
    getCourses()
      .then((items) => {
        setCourses(items)
        if (items.length) setCourseId(String(items[0].id))
      })
      .catch((failure: unknown) =>
        setLoadError(
          errorMessage(failure, 'Não foi possível carregar os cursos.'),
        ),
      )

    getCurrentAcademicPeriod()
      .then((period) => {
        setAcademicYear(String(period.academic_year))
        setAcademicTerm(String(period.academic_term))
      })
      .catch(() => {
        // O formulário ainda permite informar um período manualmente.
      })
  }, [])

  async function upload(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setUploadError('')
    setBatchResult(null)
    if (!file) {
      setUploadError('Selecione o PDF do lote que deseja enviar.')
      return
    }
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setUploadError('O arquivo enviado deve ser PDF.')
      return
    }
    if (file.size > maxUploadBytes) {
      setUploadError('O PDF excede o limite de 20 MB.')
      return
    }

    setBusyUploading(true)
    try {
      setBatchResult(await uploadReportCardBatch(file))
      setFile(null)
      setFileInputKey((key) => key + 1)
    } catch (failure) {
      setUploadError(
        errorMessage(failure, 'Não foi possível enviar o lote de boletins.'),
      )
    } finally {
      setBusyUploading(false)
    }
  }

  async function search(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setSearchError('')
    setHasSearched(false)
    if (Boolean(academicYear) !== Boolean(academicTerm)) {
      setSearchError('Informe o ano e o período letivo juntos.')
      return
    }
    if (
      academicTerm &&
      (Number(academicTerm) < 1 || Number(academicTerm) > 3)
    ) {
      setSearchError('O período letivo deve ser 1, 2 ou 3.')
      return
    }

    setBusySearching(true)
    try {
      const result = await searchReportCards({
        course_id: Number(courseId),
        class_name: className.trim(),
        ...(academicYear && academicTerm
          ? {
              academic_year: Number(academicYear),
              academic_term: Number(academicTerm),
            }
          : {}),
      })
      setReports(result)
      setHasSearched(true)
    } catch (failure) {
      setSearchError(
        errorMessage(failure, 'Não foi possível consultar os boletins.'),
      )
    } finally {
      setBusySearching(false)
    }
  }

  return (
    <div className="mx-auto max-w-295">
      <div className="mb-7">
        <span className="text-[10px] font-bold tracking-[1.05px] text-[#7b8996]">
          BOLETINS ESCOLARES
        </span>
        <h1 className="text-boletim-navy my-2 mb-1.5 text-[29px] font-bold tracking-[-0.8px] max-[620px]:text-[25px]">
          Gerenciar boletins
        </h1>
        <p className="text-boletim-muted m-0 text-[13px] leading-[1.65]">
          Envie lotes em PDF e consulte boletins individuais disponibilizados.
        </p>
      </div>

      {loadError && (
        <FeedbackMessage variant="error" className="mb-4">
          {loadError}
        </FeedbackMessage>
      )}

      <div className="grid grid-cols-2 gap-4 max-[850px]:grid-cols-1">
        <section className="border-boletim-border rounded-[11px] border bg-white p-5 shadow-[0_2px_6px_#23394a08] max-[620px]:p-[14px]">
          <div className="text-boletim-navy mb-4 flex items-center gap-2">
            <FileUp size={18} />
            <h2 className="m-0 text-[15px] font-semibold">
              Enviar lote de boletins
            </h2>
          </div>
          <p className="text-boletim-muted mb-4 text-xs/5">
            Selecione o PDF institucional do lote. O sistema identifica o curso,
            a turma e o período pelo documento.
          </p>
          <form className="flex flex-col gap-4" onSubmit={upload}>
            <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
              Arquivo PDF (máximo 20 MB)
              <TextInput
                key={fileInputKey}
                type="file"
                accept="application/pdf,.pdf"
                onChange={(event) => setFile(event.target.files?.[0] ?? null)}
                aria-label="Arquivo PDF"
              />
            </label>
            {uploadError && (
              <FeedbackMessage variant="error">{uploadError}</FeedbackMessage>
            )}
            {batchResult && (
              <FeedbackMessage variant="success">
                Lote cadastrado: {batchResult.report_count} boletins de{' '}
                {batchResult.course}, turma {batchResult.class_name} —{' '}
                {batchResult.academic_year}, período {batchResult.academic_term}
                .
              </FeedbackMessage>
            )}
            <Button className="self-start" disabled={busyUploading}>
              {busyUploading ? 'Enviando…' : 'Enviar lote'}
              {!busyUploading && <ArrowUpRight size={15} />}
            </Button>
          </form>
        </section>

        <section className="border-boletim-border rounded-[11px] border bg-white p-5 shadow-[0_2px_6px_#23394a08] max-[620px]:p-[14px]">
          <div className="text-boletim-navy mb-4 flex items-center gap-2">
            <Search size={18} />
            <h2 className="m-0 text-[15px] font-semibold">
              Consultar boletins individuais
            </h2>
          </div>
          <form className="flex flex-col gap-3.5" onSubmit={search}>
            <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
              Curso
              <select
                className="border-boletim-border bg-boletim-surface text-boletim-text focus:border-boletim-teal h-10 w-full rounded-md border px-[11px] text-xs outline-none"
                value={courseId}
                onChange={(event) => setCourseId(event.target.value)}
                required
                disabled={!courses.length}
              >
                <option value="" disabled>
                  Selecione um curso
                </option>
                {courses.map((course) => (
                  <option key={course.id} value={course.id}>
                    {course.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
              Turma
              <TextInput
                value={className}
                onChange={(event) => setClassName(event.target.value)}
                maxLength={100}
                placeholder="Ex.: 1A"
                required
              />
            </label>
            <div className="grid grid-cols-2 gap-3">
              <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
                Ano letivo
                <TextInput
                  type="number"
                  min={1}
                  value={academicYear}
                  onChange={(event) => setAcademicYear(event.target.value)}
                  placeholder="Período corrente"
                />
              </label>
              <label className="flex flex-col gap-[7px] text-[11px] font-semibold text-[#465768]">
                Período
                <TextInput
                  type="number"
                  min={1}
                  max={3}
                  value={academicTerm}
                  onChange={(event) => setAcademicTerm(event.target.value)}
                  placeholder="1, 2 ou 3"
                />
              </label>
            </div>
            <p className="text-boletim-muted m-0 text-[10px]/4">
              Deixe ano e período vazios para usar o período letivo corrente.
            </p>
            {searchError && (
              <FeedbackMessage variant="error">{searchError}</FeedbackMessage>
            )}
            <Button
              className="self-start"
              disabled={busySearching || !courses.length}
            >
              {busySearching ? 'Consultando…' : 'Consultar boletins'}
            </Button>
          </form>
        </section>
      </div>

      {hasSearched && (
        <section className="border-boletim-border mt-5 rounded-[11px] border bg-white shadow-[0_2px_6px_#23394a08]">
          <div className="border-boletim-border flex items-center justify-between border-b px-5 py-4">
            <h2 className="text-boletim-navy m-0 text-[14px] font-semibold">
              Boletins encontrados
            </h2>
            <span className="rounded-[20px] bg-[#edf3f6] px-2 py-[3px] text-[10px] font-bold text-[#536272]">
              {reports.length}
            </span>
          </div>
          {reports.length ? (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-[11px]">
                <thead>
                  <tr className="bg-[#f7f9fa] text-[9px] font-bold tracking-[0.7px] text-[#7b8996]">
                    <th className="px-5 py-3">ALUNO</th>
                    <th className="px-4 py-3">CURSO</th>
                    <th className="px-4 py-3">TURMA</th>
                    <th className="px-4 py-3">PERÍODO</th>
                  </tr>
                </thead>
                <tbody>
                  {reports.map((report) => (
                    <tr
                      className="border-boletim-border text-boletim-text border-t"
                      key={report.report_card_id}
                    >
                      <td className="px-5 py-3.5 font-semibold">
                        {report.student_name}
                      </td>
                      <td className="px-4 py-3.5">{report.course}</td>
                      <td className="px-4 py-3.5">{report.class_name}</td>
                      <td className="px-4 py-3.5">
                        {report.academic_year} / {report.academic_term}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-boletim-muted m-0 px-5 py-6 text-xs">
              Nenhum boletim foi encontrado para os filtros informados.
            </p>
          )}
        </section>
      )}
    </div>
  )
}
