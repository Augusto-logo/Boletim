import { errorMessage } from '@utils/errors'

export function requestError(error: unknown, fallback: string): Error {
  return new Error(errorMessage(error, fallback))
}

export function normalizeWhatsappNumber(phoneNumber: string): string {
  return phoneNumber.replace(/^\+55/, '')
}
