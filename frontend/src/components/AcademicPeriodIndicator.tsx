import { useEffect, useState } from 'react'
import { CalendarDays } from 'lucide-react'

import {
  getCurrentAcademicPeriod,
  type AcademicPeriod,
} from '@api/academicPeriod'

export function AcademicPeriodIndicator() {
  const [period, setPeriod] = useState<AcademicPeriod | null>(null)
  const [loading, setLoading] = useState(true)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    getCurrentAcademicPeriod()
      .then(setPeriod)
      .catch(() => setFailed(true))
      .finally(() => setLoading(false))
  }, [])

  const periodLabel = loading
    ? '…'
    : failed
      ? 'Indisponível'
      : period
        ? `${period.academic_year} / ${period.academic_term}º`
        : 'Não configurado'

  return (
    <span
      aria-label={`Período letivo corrente: ${periodLabel}`}
      className="text-boletim-muted inline-flex min-w-0 items-center gap-1.5 whitespace-nowrap text-xs font-semibold tabular-nums max-[620px]:max-w-[34vw] max-[620px]:gap-1 max-[620px]:text-[10px]"
    >
      <CalendarDays className="text-boletim-teal shrink-0" size={16} />
      <span className="truncate">{periodLabel}</span>
    </span>
  )
}
