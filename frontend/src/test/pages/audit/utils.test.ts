import { describe, expect, it } from 'vitest'

import {
  formatAuditDateTime,
  labelsFromOptions,
  maskPhone,
  metadataEntries,
  sanitizeMetadata,
} from '@pages/audit/utils'

describe('audit utils', () => {
  it('formats timestamps in the Brazilian date and time format', () => {
    expect(formatAuditDateTime('2026-03-10T12:30:45')).toMatch(
      /10\/03\/2026,?\s12:30:45/,
    )
    expect(formatAuditDateTime('not-a-date')).toBe('not-a-date')
  })

  it('masks phone numbers while preserving country, area and last digits', () => {
    expect(maskPhone('5511999999999')).toBe('5511*****9999')
    expect(maskPhone('+55 (11) 99999-9999')).toBe('5511*****9999')
    expect(maskPhone('1234')).toBe('****')
  })

  it('drops secrets and masks phones in nested metadata', () => {
    expect(
      sanitizeMetadata({
        password: 'do-not-show',
        token: 'do-not-show',
        phone: '5511999999999',
        nested: { telefone: '(11) 99999-9999', safe: 1 },
        items: [{ authorization: 'Bearer secret', report_count: 2 }],
      }),
    ).toEqual({
      phone: '5511*****9999',
      nested: { telefone: '5511*****9999', safe: 1 },
      items: [{ report_count: 2 }],
    })
  })

  it('turns metadata into readable key-value entries', () => {
    expect(
      metadataEntries({
        password: 'do-not-show',
        phone: '5511999999999',
        nested: { safe: true, empty: null },
        items: ['first', 'second'],
      }),
    ).toEqual([
      { key: 'phone', value: '5511*****9999' },
      { key: 'nested.safe', value: 'Sim' },
      { key: 'nested.empty', value: '—' },
      { key: 'items[0]', value: 'first' },
      { key: 'items[1]', value: 'second' },
    ])
  })

  it('prefers option labels and falls back to local labels', () => {
    expect(
      labelsFromOptions({ 'account.create': 'Local' }, [
        { value: 'account.create', label: 'Da API' },
      ]),
    ).toEqual({ 'account.create': 'Da API' })
  })
})
