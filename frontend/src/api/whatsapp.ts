import { api } from '@api/client'

export type WhatsAppConnectionStatus =
  'not_configured' | 'pairing' | 'connected' | 'disconnected'

export type WhatsAppStatusResponse = {
  status: WhatsAppConnectionStatus
  phone_number: string | null
}

export type WhatsAppPairingResponse = {
  code: string
  status: 'pairing'
}

export async function getWhatsAppStatus(): Promise<WhatsAppStatusResponse> {
  const { data } = await api.get<WhatsAppStatusResponse>('/whatsapp/status')
  return data
}

export async function requestWhatsAppPairing(
  phoneNumber: string,
): Promise<WhatsAppPairingResponse> {
  const { data } = await api.post<WhatsAppPairingResponse>(
    '/whatsapp/pairing',
    {
      phone_number: phoneNumber,
    },
  )
  return data
}

export async function pingWhatsApp(): Promise<void> {
  await api.post('/whatsapp/ping')
}

export async function deleteWhatsAppRegistration(): Promise<void> {
  await api.delete('/whatsapp/registration')
}
