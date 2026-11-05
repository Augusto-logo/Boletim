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
    course_ids: [],
  }

  it('prepares the account status update payload', () => {
    expect(professorUpdatePayload(professor)).toEqual({
      is_active: false,
    })
  })

  it('validates required identity/password fields and optional phone numbers', () => {
    const empty: ProfessorDraft = {
      username: '',
      display_name: ' ',
      whatsapp_number: '',
      password: '',
    }
    expect(validateProfessorDraft(empty)).toEqual({
      display_name: 'Informe o nome completo.',
      username: 'Informe o usuário.',
      password: 'Informe a senha temporária.',
    })
    expect(
      validateProfessorDraft({
        username: 'professor',
        display_name: 'Professora',
        whatsapp_number: '',
        password: 'temporary-password',
      }),
    ).toEqual({})
    expect(
      validateProfessorDraft({
        username: 'professor',
        display_name: 'Professora',
        whatsapp_number: '(31) 9 9999-0000',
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
