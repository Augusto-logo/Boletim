import { describe, expect, it } from 'vitest'

import {
  normalizeDdd,
  normalizeLocalPhone,
  responsiblePhone,
  validResponsiblePhone,
} from '@pages/send-report-card/utils'

describe('send report-card form utilities', () => {
  it('keeps only up to two DDD digits', () => {
    expect(normalizeDdd('(33)')).toBe('33')
    expect(normalizeDdd('3a355')).toBe('33')
  })

  it('keeps only up to nine local phone digits', () => {
    expect(normalizeLocalPhone('9999-99999')).toBe('999999999')
    expect(normalizeLocalPhone('9999999999')).toBe('999999999')
  })

  it('accepts Brazilian local phone lengths and adds country code', () => {
    expect(validResponsiblePhone('33', '99999999')).toBe(true)
    expect(validResponsiblePhone('33', '999999999')).toBe(true)
    expect(validResponsiblePhone('3', '99999999')).toBe(false)
    expect(validResponsiblePhone('33', '9999999')).toBe(false)
    expect(responsiblePhone('33', '99999999')).toBe('553399999999')
  })
})
