import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { Button } from '@components/Button'

describe('Button', () => {
  it('does not show a wait cursor just because it is disabled', () => {
    render(<Button disabled>Salvar</Button>)

    const button = screen.getByRole('button', { name: 'Salvar' })
    expect(button).toBeDisabled()
    expect(button).toHaveClass('disabled:cursor-not-allowed')
    expect(button).not.toHaveClass('disabled:cursor-wait')
  })
})
