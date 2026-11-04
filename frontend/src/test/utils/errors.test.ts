import { describe, expect, it } from 'vitest'

import {
  apiProblem,
  errorMessage,
  fieldErrors,
  reportCardOptionsErrorMessage,
  UserFacingError,
} from '@utils/errors'

describe('API error utilities', () => {
  it('reads standard problem details and field errors', () => {
    const failure = {
      isAxiosError: true,
      response: {
        status: 422,
        data: {
          type: 'about:blank',
          title: 'Dados inválidos',
          status: 422,
          detail: 'Revise os campos informados.',
          errors: [
            { field: 'username', message: 'Username inválido.' },
            { field: 'phone_number', message: 'Telefone inválido.' },
          ],
        },
      },
    }
    expect(apiProblem(failure)?.status).toBe(422)
    expect(fieldErrors(failure)).toEqual({
      username: 'Username inválido.',
      phone_number: 'Telefone inválido.',
    })
    expect(errorMessage(failure, 'fallback')).toBe(
      'Revise os campos informados.',
    )
  })

  it('uses the detail from general problem responses', () => {
    const duplicate = {
      isAxiosError: true,
      response: {
        status: 409,
        data: {
          type: 'about:blank',
          title: 'Conflito',
          status: 409,
          detail: 'Este username já está em uso.',
        },
      },
    }
    expect(errorMessage(duplicate, 'fallback')).toBe(
      'Este username já está em uso.',
    )
  })

  it('explains when the current academic period is not configured', () => {
    const failure = {
      isAxiosError: true,
      response: {
        status: 409,
        data: {
          type: 'about:blank',
          title: 'Conflito',
          status: 409,
          detail: 'O período letivo atual não está configurado.',
        },
      },
    }
    expect(reportCardOptionsErrorMessage(failure)).toBe(
      'Formulário indisponível até que um Administrador configure o período letivo corrente.',
    )
  })

  it('keeps problem details when a service wraps the original error', () => {
    const failure = {
      isAxiosError: true,
      response: {
        status: 422,
        data: {
          type: 'about:blank',
          title: 'Dados inválidos',
          status: 422,
          detail: 'Revise os campos informados.',
          errors: [
            { field: 'confirmation', message: 'As senhas não coincidem.' },
          ],
        },
      },
    }
    const wrapped = new UserFacingError('Revise os campos informados.', {
      cause: failure,
    })

    expect(apiProblem(wrapped)?.status).toBe(422)
    expect(fieldErrors(wrapped)).toEqual({
      confirmation: 'As senhas não coincidem.',
    })
    expect(errorMessage(wrapped, 'fallback')).toBe(
      'Revise os campos informados.',
    )
  })

  it('falls back for non-problem errors and malformed payloads', () => {
    expect(errorMessage(new Error('network down'), 'fallback')).toBe('fallback')
    expect(fieldErrors(new Error('network down'))).toEqual({})
    expect(
      apiProblem({
        isAxiosError: true,
        response: { data: { detail: 'legacy payload' } },
      }),
    ).toBeNull()
  })
})
