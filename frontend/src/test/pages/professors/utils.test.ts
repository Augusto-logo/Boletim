import { describe, expect, it } from 'vitest'

import type { Professor, ProfessorDraft } from '@pages/professors/types'
import {
  professorFieldErrors,
  professorUpdatePayload,
  validateProfessorDraft,
} from '@pages/professors/utils'

describe('professor utilities', () => {
  const professor: Professor = {
    id: 12,
    username: 'professor',
    display_name: 'Professora',
    whatsapp_number: '+5531999990000',
    is_active: true,
  }

  it('prepares the update payload with national phone digits', () => {
    expect(professorUpdatePayload(professor)).toEqual({
      username: 'professor',
      display_name: 'Professora',
      whatsapp_number: '31999990000',
      is_active: false,
    })
  })

  it('validates required draft fields and the basic phone rule', () => {
    const empty: ProfessorDraft = {
      username: '',
      display_name: ' ',
      whatsapp_number: '',
      password: '',
    }
    expect(validateProfessorDraft(empty)).toEqual({
      display_name: 'Informe o nome completo.',
      username: 'Informe o usuário.',
      whatsapp_number: 'Informe o WhatsApp.',
      password: 'Informe a senha temporária.',
    })
    expect(
      validateProfessorDraft({
        username: 'professor',
        display_name: 'Professora',
        whatsapp_number: '31999990000',
        password: 'temporary-password',
      }),
    ).toEqual({})
  })

  it('maps backend field names to the form fields', () => {
    expect(
      professorFieldErrors({
        name: 'Nome inválido.',
        phone_number: 'Telefone inválido.',
        username: 'Username inválido.',
      }),
    ).toEqual({
      display_name: 'Nome inválido.',
      whatsapp_number: 'Telefone inválido.',
      username: 'Username inválido.',
    })
  })
})
