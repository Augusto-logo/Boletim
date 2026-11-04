import { describe, expect, it } from 'vitest'

import {
  prepareProfileUpdate,
  toProfile,
  validatePassword,
  validateProfile,
} from '@pages/profile/utils'

describe('profile utilities', () => {
  it('maps the API profile and prepares update payloads', () => {
    expect(
      toProfile({
        name: 'Admin',
        username: 'admin',
        phone_number: '+5533998605771',
      }),
    ).toEqual({
      display_name: 'Admin',
      username: 'admin',
      phone_number: '(33) 9 9860-5771',
    })
    expect(
      prepareProfileUpdate(
        {
          display_name: ' Admin ',
          username: ' admin ',
          phone_number: '(33) 9 9860-5771',
        },
        true,
      ),
    ).toEqual({
      name: 'Admin',
      username: 'admin',
      phone_number: '5533998605771',
    })
  })

  it('validates required profile fields and the basic phone rule', () => {
    expect(
      validateProfile(
        { display_name: ' ', username: '', phone_number: '' },
        { usernameReadOnly: false, phoneError: 'Telefone inválido.' },
      ),
    ).toEqual({
      display_name: 'Informe o nome de exibição.',
      username: 'Informe o username.',
      phone_number: 'Telefone inválido.',
    })
    expect(
      validateProfile(
        { display_name: 'Admin', username: 'admin', phone_number: '' },
        { usernameReadOnly: true, phoneError: '' },
      ),
    ).toEqual({})
  })

  it('requires the current password and matching confirmation', () => {
    expect(validatePassword('', '', '')).toEqual({
      current_password: 'Informe sua senha atual.',
      new_password: 'Informe a nova senha.',
      confirmation: 'Confirme a nova senha.',
    })
    expect(validatePassword('current', 'new-password', 'different')).toEqual({
      confirmation: 'As senhas não correspondem.',
    })
    expect(validatePassword('current', 'new-password', 'new-password')).toEqual(
      {},
    )
  })
})
