import axios from 'axios'

export function errorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail
    if (Array.isArray(detail))
      return detail
        .map((item) => (typeof item === 'string' ? item : item.msg))
        .join(' ')
    if (typeof detail === 'string') return detail
  }
  return fallback
}
