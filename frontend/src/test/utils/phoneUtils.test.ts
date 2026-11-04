import { describe, expect, it } from 'vitest'

import {
  formatBrazilPhone,
  nationalPhoneDigits,
  phoneDigits,
  validateBrazilPhone,
} from '@utils/phoneUtils'

describe('phone utilities', () => {
  it('extracts local digits from national and E.164 values', () => {
    expect(phoneDigits('(33) 9 9860-5771')).toBe('33998605771')
    expect(nationalPhoneDigits('+5533998605771')).toBe('33998605771')
    expect(nationalPhoneDigits('(55) 3222-1234')).toBe('5532221234')
  })

  it('formats Brazilian phones as typed', () => {
    expect(formatBrazilPhone('33998605771')).toBe('(33) 9 9860-5771')
    expect(formatBrazilPhone('+553332221234')).toBe('(33) 3222-1234')
  })

  it('validates the basic DDD and number length', () => {
    expect(validateBrazilPhone('')).toBe('')
    expect(validateBrazilPhone('(33) 9 9860-5771')).toBe('')
    expect(validateBrazilPhone('119999')).toBe(
      'Informe DDD e número com 10 ou 11 dígitos.',
    )
    expect(validateBrazilPhone('01999999999')).toBe('Informe um DDD válido.')
  })
})
