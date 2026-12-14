import { useState } from 'react'
import { Eye, EyeOff, FileUp, Search, Trash2 } from 'lucide-react'

import type { ReportCardBatch } from './types'

type ReportCardBatchesTableProps = {
  batches: ReportCardBatch[]
  loading: boolean
  loadFailed: boolean
  onDeleteBatch: (batch: ReportCardBatch) => void
  onViewBatch: (batch: ReportCardBatch) => void
}

export function ReportCardBatchesTable({
  batches,
  loading,
  loadFailed,
  onDeleteBatch,
  onViewBatch,
}: ReportCardBatchesTableProps) {
  const [search, setSearch] = useState('')
  const [visiblePasswords, setVisiblePasswords] = useState<Set<number>>(
    () => new Set(),
  )
  const query = search.trim().toLocaleLowerCase('pt-BR')
  const visibleBatches = batches.filter((batch) =>
    [
      batch.course,
      batch.class_name,
      String(batch.academic_year),
      String(batch.academic_term),
    ]
      .join(' ')
      .toLocaleLowerCase('pt-BR')
      .includes(query),
  )

  return (
    <section className="border-boletim-border bg-boletim-surface overflow-hidden rounded-[11px] border shadow-sm">
      <div className="border-boletim-border flex items-center justify-between gap-[15px] border-b px-[22px] py-5 max-[620px]:flex-col max-[620px]:items-start">
        <div className="flex items-center gap-[10px]">
          <h2 className="text-boletim-navy m-0 text-[15px]">
            Lotes cadastrados
          </h2>
          <span className="bg-boletim-background text-boletim-muted rounded-[20px] px-2 py-[3px] text-[10px] font-bold">
            {batches.length}
          </span>
        </div>
        <label className="border-boletim-border text-boletim-muted flex h-9 min-w-[min(290px,50%)] items-center gap-2 rounded-md border px-[10px] max-[620px]:w-full">
          <Search size={16} />
          <input
            className="text-boletim-text w-full min-w-0 border-0 text-[11px] outline-none"
            aria-label="Buscar lote"
            placeholder="Buscar por curso, turma ou período"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
      </div>
      {loading ? (
        <div className="text-boletim-muted flex min-h-[150px] items-center justify-center text-xs">
          Carregando lotes…
        </div>
      ) : visibleBatches.length ? (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left whitespace-nowrap">
            <thead>
              <tr>
                <th className="bg-boletim-background text-boletim-muted h-10 px-4 text-[9px] font-bold tracking-[0.7px] first:pl-[22px]">
                  CURSO
                </th>
                <th className="bg-boletim-background text-boletim-muted h-10 px-4 text-[9px] font-bold tracking-[0.7px]">
                  TURMA
                </th>
                <th className="bg-boletim-background text-boletim-muted h-10 px-4 text-[9px] font-bold tracking-[0.7px]">
                  PERÍODO LETIVO
                </th>
                <th className="bg-boletim-background text-boletim-muted h-10 px-4 text-[9px] font-bold tracking-[0.7px] last:pr-[22px]">
                  ALUNOS
                </th>
                <th className="bg-boletim-background text-boletim-muted h-10 px-4 text-[9px] font-bold tracking-[0.7px]">
                  SENHA
                </th>
                <th
                  className="bg-boletim-background text-boletim-muted h-10 px-4 text-[9px] font-bold tracking-[0.7px]"
                  aria-label="Mostrar ou ocultar senha"
                />
                <th
                  colSpan={2}
                  className="bg-boletim-background text-boletim-muted h-10 px-4 text-center text-[9px] font-bold tracking-[0.7px] last:pr-[22px]"
                >
                  AÇÕES
                </th>
              </tr>
            </thead>
            <tbody>
              {visibleBatches.map((batch) => (
                <tr key={batch.batch_id}>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px] first:pl-[22px]">
                    <span className="text-boletim-text flex items-center gap-[9px] font-semibold">
                      <span className="bg-boletim-background text-boletim-navy grid size-7 place-items-center rounded-full text-[11px]">
                        {batch.course.slice(0, 1).toUpperCase()}
                      </span>
                      {batch.course}
                    </span>
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px]">
                    {batch.class_name}
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px]">
                    {batch.academic_year} / {batch.academic_term}
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px] last:pr-[22px]">
                    <span className="bg-boletim-background text-boletim-navy rounded-[20px] px-2 py-1 text-[10px] font-semibold">
                      {batch.report_count}
                    </span>
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-4 text-[11px]">
                    <span className="font-mono">
                      {batch.password
                        ? visiblePasswords.has(batch.batch_id)
                          ? batch.password
                          : '••••••••'
                        : 'Indisponível'}
                    </span>
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-2 text-left text-[11px]">
                    {batch.password && (
                      <button
                        type="button"
                        className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent p-[7px]"
                        aria-label={`${visiblePasswords.has(batch.batch_id) ? 'Ocultar' : 'Mostrar'} senha do lote de ${batch.course}, turma ${batch.class_name}`}
                        aria-pressed={visiblePasswords.has(batch.batch_id)}
                        onClick={() =>
                          setVisiblePasswords((current) => {
                            const next = new Set(current)
                            if (next.has(batch.batch_id))
                              next.delete(batch.batch_id)
                            else next.add(batch.batch_id)
                            return next
                          })
                        }
                      >
                        {visiblePasswords.has(batch.batch_id) ? (
                          <EyeOff size={16} />
                        ) : (
                          <Eye size={16} />
                        )}
                      </button>
                    )}
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-2 text-center text-[11px]">
                    <button
                      type="button"
                      className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-navy cursor-pointer rounded-sm border-0 bg-transparent px-2 py-[7px]"
                      aria-label={`Detalhes do lote de ${batch.course}, turma ${batch.class_name}`}
                      onClick={() => onViewBatch(batch)}
                    >
                      Detalhes
                    </button>
                  </td>
                  <td className="border-boletim-border text-boletim-muted h-[59px] border-t px-2 text-center text-[11px] last:pr-[22px]">
                    <button
                      type="button"
                      className="text-boletim-muted hover:bg-boletim-background hover:text-boletim-error cursor-pointer rounded-sm border-0 bg-transparent p-[7px]"
                      aria-label={`Excluir lote de ${batch.course}, turma ${batch.class_name}`}
                      onClick={() => onDeleteBatch(batch)}
                    >
                      <Trash2 size={16} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="text-boletim-muted flex min-h-[150px] flex-col items-center justify-center gap-2">
          <FileUp size={26} />
          <p className="m-0 text-xs">
            {loadFailed
              ? 'Não foi possível carregar os lotes.'
              : query
                ? 'Nenhum lote encontrado.'
                : 'Nenhum lote cadastrado ainda.'}
          </p>
        </div>
      )}
    </section>
  )
}
