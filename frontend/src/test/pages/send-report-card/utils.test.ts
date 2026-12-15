import { describe, expect, it } from 'vitest'

import {
  normalizeDdd,
  normalizeLocalPhone,
  phoneValidationMessage,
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
    expect(validResponsiblePhone('33', '999999999')).toBe(true)
    expect(validResponsiblePhone('3', '99999999')).toBe(false)
    expect(validResponsiblePhone('33', '9999999')).toBe(false)
    expect(responsiblePhone('33', '999999999')).toBe('5533999999999')
  })

  it.each([
    ['11', '23456789'],
    ['33', '999999999'],
  ])('accepts backend-compatible phone %s %s', (ddd, localPhone) => {
    expect(validResponsiblePhone(ddd, localPhone)).toBe(true)
  })

  it.each([
    ['00', '99999999'],
    ['20', '99999999'],
    ['33', '199999999'],
    ['33', '2345678'],
    ['33', '234567890'],
  ])(
    'rejects phone that the backend would reject: %s %s',
    (ddd, localPhone) => {
      expect(validResponsiblePhone(ddd, localPhone)).toBe(false)
    },
  )

  it('explains invalid DDD and local number prefixes', () => {
    expect(phoneValidationMessage('20', '')).toBe(
      'Informe um DDD brasileiro válido.',
    )
    expect(phoneValidationMessage('33', '199999999')).toBe(
      'Celular deve ter 9 dígitos e começar por 9.',
    )
    expect(phoneValidationMessage('33', '23456789')).toBe('')
  })
})
