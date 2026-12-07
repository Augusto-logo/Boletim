import { describe, expect, it } from 'vitest'

import type { UserAccount, UserDraft } from '@pages/users/types'
import {
  userEditPayload,
  userFieldErrors,
  userUpdatePayload,
  validateUserDraft,
  validateUserEditDraft,
} from '@pages/users/utils'

describe('user utilities', () => {
  const user: UserAccount = {
    id: 12,
    username: 'servidor',
    display_name: 'Servidor',
    is_active: true,
    is_super_user: false,
  }

  it('prepares the account status update payload', () => {
    expect(userUpdatePayload(user)).toEqual({
      is_active: false,
    })
  })

  it('validates required identity/password fields', () => {
    const empty: UserDraft = {
      username: '',
      display_name: ' ',
      password: '',
    }
    expect(validateUserDraft(empty)).toEqual({
      display_name: 'Informe o nome completo.',
      username: 'Informe o usuário.',
      password: 'Informe a senha temporária.',
    })
    expect(
      validateUserDraft({
        username: 'servidor',
        display_name: 'Servidor',
        password: 'temporary-password',
      }),
    ).toEqual({})
  })

  it('validates the edit draft and prepares its payload', () => {
    expect(validateUserEditDraft({ display_name: ' ', username: '' })).toEqual({
      display_name: 'Informe o nome completo.',
      username: 'Informe o usuário.',
    })
    expect(
      userEditPayload({
        display_name: '  Servidor Renomeado ',
        username: ' servidor-renomeado ',
      }),
    ).toEqual({
      display_name: 'Servidor Renomeado',
      username: 'servidor-renomeado',
    })
  })

  it('maps backend field names to the form fields', () => {
    expect(
      userFieldErrors({
        name: 'Nome inválido.',
        username: 'Username inválido.',
      }),
    ).toEqual({
      display_name: 'Nome inválido.',
      username: 'Username inválido.',
    })
  })
})
