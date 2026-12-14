"""Closed vocabulary for audit actions, targets, and results."""

from enum import StrEnum


class AuditAction(StrEnum):
    """Business actions recorded in the audit trail."""

    ACCOUNT_CREATE = "account.create"
    ACCOUNT_UPDATE = "account.update"
    ACCOUNT_DEACTIVATE = "account.deactivate"
    ACCOUNT_REACTIVATE = "account.reactivate"
    ACCOUNT_DELETE = "account.delete"
    ACCOUNT_PASSWORD_RESET = "account.password_reset"
    COURSE_CREATE = "course.create"
    COURSE_UPDATE = "course.update"
    COURSE_DELETE = "course.delete"
    BATCH_IMPORT = "batch.import"
    BATCH_DELETE = "batch.delete"
    ACADEMIC_PERIOD_UPDATE = "academic_period.update"
    WHATSAPP_PAIRING = "whatsapp.pairing"
    WHATSAPP_TEST = "whatsapp.test"
    WHATSAPP_REMOVE = "whatsapp.remove"
    REPORT_CARD_SEND = "report_card.send"


class AuditTargetType(StrEnum):
    """Kinds of targets an audit event can refer to."""

    USER = "user"
    COURSE = "course"
    BATCH = "batch"
    REPORT_CARD = "report_card"
    ACADEMIC_PERIOD = "academic_period"
    WHATSAPP_ACCOUNT = "whatsapp_account"


class AuditResult(StrEnum):
    """Outcome of the audited operation."""

    SUCCESS = "success"
    FAILURE = "failure"
    UNCERTAIN = "uncertain"


AUDIT_ACTION_LABELS: dict[AuditAction, str] = {
    AuditAction.ACCOUNT_CREATE: "Criação de conta",
    AuditAction.ACCOUNT_UPDATE: "Atualização de conta",
    AuditAction.ACCOUNT_DEACTIVATE: "Desativação de conta",
    AuditAction.ACCOUNT_REACTIVATE: "Reativação de conta",
    AuditAction.ACCOUNT_DELETE: "Exclusão de conta",
    AuditAction.ACCOUNT_PASSWORD_RESET: "Redefinição de senha de conta",
    AuditAction.COURSE_CREATE: "Criação de curso",
    AuditAction.COURSE_UPDATE: "Atualização de curso",
    AuditAction.COURSE_DELETE: "Exclusão de curso",
    AuditAction.BATCH_IMPORT: "Importação de lote",
    AuditAction.BATCH_DELETE: "Exclusão de lote",
    AuditAction.ACADEMIC_PERIOD_UPDATE: "Atualização do período letivo",
    AuditAction.WHATSAPP_PAIRING: "Pareamento do WhatsApp",
    AuditAction.WHATSAPP_TEST: "Teste de conexão do WhatsApp",
    AuditAction.WHATSAPP_REMOVE: "Desvinculação do WhatsApp",
    AuditAction.REPORT_CARD_SEND: "Envio de boletim",
}

AUDIT_RESULT_LABELS: dict[AuditResult, str] = {
    AuditResult.SUCCESS: "Sucesso",
    AuditResult.FAILURE: "Falha",
    AuditResult.UNCERTAIN: "Incerto",
}

AUDIT_TARGET_TYPE_LABELS: dict[AuditTargetType, str] = {
    AuditTargetType.USER: "Usuário",
    AuditTargetType.COURSE: "Curso",
    AuditTargetType.BATCH: "Lote",
    AuditTargetType.REPORT_CARD: "Boletim",
    AuditTargetType.ACADEMIC_PERIOD: "Período letivo",
    AuditTargetType.WHATSAPP_ACCOUNT: "Conta do WhatsApp",
}
