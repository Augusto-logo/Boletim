import { api } from '@api/client'
import type { ReportCardSelectionOptions } from './types'

export async function getReportCardSelectionOptions(): Promise<ReportCardSelectionOptions> {
  const { data } = await api.get<ReportCardSelectionOptions>(
    '/report-cards/options',
  )
  return data
}

export async function sendReportCard(
  reportCardId: number,
  phone: string,
): Promise<void> {
  await api.post('/whatsapp/send-pdf', {
    report_card_id: reportCardId,
    phone,
  })
}
