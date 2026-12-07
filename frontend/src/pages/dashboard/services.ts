import { api } from '@api/client'
import { errorMessage } from '@utils/errors'
import type { DashboardSummary } from './types'

export async function getDashboardSummary(): Promise<DashboardSummary> {
  try {
    const { data } = await api.get<DashboardSummary>('/dashboard')
    return data
  } catch (error) {
    throw new Error(
      errorMessage(error, 'Não foi possível carregar o total de Usuários.'),
    )
  }
}
