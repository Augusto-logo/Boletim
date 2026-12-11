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
