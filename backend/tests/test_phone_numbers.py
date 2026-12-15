"""Tests for Brazilian recipient phone validation and normalization."""

import pytest
from pydantic import ValidationError

from core.phone_numbers import normalize_brazilian_phone
from whatsapp.schemas import SendPdfRequest


@pytest.mark.parametrize(
    ("phone", "normalized"),
    [
        ("551123456789", "+551123456789"),
        ("553323456789", "+553323456789"),
        ("5533999999999", "+5533999999999"),
    ],
)
def test_normalize_valid_brazilian_numbers(phone: str, normalized: str) -> None:
    assert normalize_brazilian_phone(phone) == normalized


@pytest.mark.parametrize(
    "phone",
    [
        "5500999999999",  # DDD com zero à esquerda
        "5520999999999",  # DDD inexistente
        "553319999999",  # telefone fixo fora da faixa 2–5
        "5533234567",  # telefone local curto
        "5533234567890",  # telefone local longo
        "+5533999999999",  # API recebe dígitos sem prefixo +
        "５５３３９９９９９９９９",  # dígitos não ASCII
    ],
)
def test_reject_invalid_brazilian_numbers(phone: str) -> None:
    with pytest.raises(ValueError):
        normalize_brazilian_phone(phone)


def test_send_pdf_request_explains_phone_format() -> None:
    with pytest.raises(ValidationError) as error:
        SendPdfRequest(report_card_id=1, phone="5520999999999")

    assert error.value.errors()[0]["ctx"]["error"].args[0] == (
        "Informe um DDD brasileiro válido e um telefone fixo de 8 dígitos iniciado "
        "por 2–5 ou celular de 9 dígitos iniciado por 9."
    )
