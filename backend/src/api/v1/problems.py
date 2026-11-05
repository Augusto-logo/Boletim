"""RFC 9457 problem details and application field errors."""

from collections.abc import Mapping
from logging import getLogger
from typing import Any

from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = getLogger(__name__)


def problem_response(
    status_code: int,
    title: str,
    detail: str,
    *,
    errors: list[dict[str, str]] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": "about:blank",
        "title": title,
        "status": status_code,
        "detail": detail,
    }
    if errors:
        body["errors"] = errors
    return JSONResponse(
        status_code=status_code,
        content=body,
        headers=dict(headers) if headers else None,
        media_type="application/problem+json",
    )


def _validation_message(field: str) -> str:
    messages = {
        "username": "Username inválido.",
        "password": "Senha inválida. Verifique os requisitos e tente novamente.",
        "confirmation": "A confirmação da senha não corresponde.",
        "new_password": "A nova senha deve ter pelo menos 9 caracteres.",
        "current_password": "Senha atual inválida.",
        "name": "Nome inválido.",
        "phone_number": "Telefone inválido. Informe DDD e número.",
        "phone": "Telefone inválido. Informe DDD e número.",
        "role": "Perfil de acesso inválido.",
        "course_ids": "A seleção de cursos é inválida.",
        "class_name": "Turma inválida.",
        "academic_year": "Ano letivo inválido.",
        "academic_term": "Período letivo inválido.",
        "course_id": "Curso inválido.",
        "request": "Solicitação inválida.",
        "report_card_id": "Boletim inválido.",
        "file": "Arquivo inválido.",
    }
    return messages.get(field, "Valor inválido.")


def field_http_exception(status_code: int, field: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail={"field": field, "message": message},
    )


def _direct_field(location: tuple[object, ...]) -> str:
    for part in location:
        if isinstance(part, str) and part not in {
            "body",
            "query",
            "path",
            "header",
            "cookie",
        }:
            return part
    return "request"


def _request_validation_errors(
    exc: RequestValidationError,
) -> list[dict[str, str]]:
    fields: dict[str, str] = {}
    for item in exc.errors():
        field = _direct_field(item.get("loc", ()))
        fields.setdefault(field, _validation_message(field))
    return [{"field": field, "message": message} for field, message in fields.items()]


def _http_error_payload(detail: object) -> tuple[str, list[dict[str, str]] | None]:
    if isinstance(detail, str):
        return detail, None
    if isinstance(detail, dict):
        field = detail.get("field")
        message = detail.get("message")
        if isinstance(field, str) and isinstance(message, str):
            return "Revise os campos informados.", [
                {"field": field, "message": message}
            ]
    return "Não foi possível concluir a solicitação.", None


async def request_validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = _request_validation_errors(exc)
    return problem_response(
        422,
        "Dados inválidos",
        "Revise os campos informados.",
        errors=errors,
    )


async def http_exception_handler(
    _request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    detail, errors = _http_error_payload(exc.detail)
    titles = {
        400: "Solicitação inválida",
        401: "Não autenticado",
        403: "Acesso negado",
        404: "Não encontrado",
        405: "Método não permitido",
        409: "Conflito",
        413: "Conteúdo muito grande",
        415: "Formato não suportado",
        422: "Dados inválidos",
        429: "Tentativas limitadas",
        500: "Erro interno",
        502: "Falha em serviço externo",
        503: "Serviço indisponível",
    }
    if exc.status_code >= 500:
        detail = "Ocorreu um erro inesperado. Tente novamente mais tarde."
        errors = None
    default_details = {
        "Not Found": "Recurso não encontrado.",
        "Method Not Allowed": "Método não permitido.",
    }
    detail = default_details.get(detail, detail)
    return problem_response(
        exc.status_code,
        titles.get(exc.status_code, "Não foi possível concluir a solicitação"),
        detail,
        errors=errors,
        headers=exc.headers,
    )


async def unhandled_exception_handler(
    _request: Request, _exc: Exception
) -> JSONResponse:
    logger.exception("Unhandled API exception", exc_info=_exc)
    return problem_response(
        500,
        "Erro interno",
        "Ocorreu um erro inesperado. Tente novamente mais tarde.",
    )
