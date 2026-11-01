import { api } from '@api/client'
import { errorMessage } from '@utils/errors'

export type DashboardSummary = { professor_count: number }

export async function getDashboardSummary(): Promise<DashboardSummary> {
  try {
    const { data } = await api.get<DashboardSummary>('/admin/dashboard')
    return data
  } catch (error) {
    throw new Error(
      errorMessage(error, 'Não foi possível carregar o total de Professores.'),
    )
  }
}
