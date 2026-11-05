import { apiProblem } from '@utils/errors'
import { api } from './client'

export type AcademicPeriod = {
  academic_year: number
  academic_term: number
}

export async function getCurrentAcademicPeriod(): Promise<AcademicPeriod | null> {
  try {
    const { data } = await api.get<AcademicPeriod>(
      '/report-cards/current-period',
    )
    return data
  } catch (error) {
    if (apiProblem(error)?.status === 404) return null
    throw error
  }
}

export async function updateCurrentAcademicPeriod(
  period: AcademicPeriod,
): Promise<AcademicPeriod> {
  const { data } = await api.put<AcademicPeriod>(
    '/report-cards/current-period',
    period,
  )
  return data
}

export function academicPeriodLabel(period: AcademicPeriod): string {
  return `${period.academic_year} / ${period.academic_term}`
}
