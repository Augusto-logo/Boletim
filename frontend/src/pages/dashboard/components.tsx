import { FeedbackMessage } from '@components/FeedbackMessage'

export function DashboardLoadError() {
  return (
    <FeedbackMessage variant="error" className="mb-5">
      Não foi possível carregar o total de Professores.
    </FeedbackMessage>
  )
}
