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
      }),
    ).toEqual({
      display_name: 'Admin',
      username: 'admin',
    })
    expect(
      prepareProfileUpdate(
        {
          display_name: ' Admin ',
          username: ' admin ',
        },
        true,
      ),
    ).toEqual({
      name: 'Admin',
      username: 'admin',
    })
    expect(
      prepareProfileUpdate(
        {
          display_name: 'Admin',
          username: 'admin',
        },
        false,
      ),
    ).toEqual({
      name: 'Admin',
    })
  })

  it('validates required profile fields', () => {
    expect(
      validateProfile(
        { display_name: ' ', username: '' },
        { usernameReadOnly: false },
      ),
    ).toEqual({
      display_name: 'Informe o nome de exibição.',
      username: 'Informe o username.',
    })
    expect(
      validateProfile(
        { display_name: 'Admin', username: '' },
        { usernameReadOnly: true },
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
