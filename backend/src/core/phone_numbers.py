"""Validation and normalization for Brazilian phone numbers."""

import re

_BRAZILIAN_DDDS = {
    "11",
    "12",
    "13",
    "14",
    "15",
    "16",
    "17",
    "18",
    "19",
    "21",
    "22",
    "24",
    "27",
    "28",
    "31",
    "32",
    "33",
    "34",
    "35",
    "37",
    "38",
    "41",
    "42",
    "43",
    "44",
    "45",
    "46",
    "47",
    "48",
    "49",
    "51",
    "53",
    "54",
    "55",
    "61",
    "62",
    "63",
    "64",
    "65",
    "66",
    "67",
    "68",
    "69",
    "71",
    "73",
    "74",
    "75",
    "77",
    "79",
    "81",
    "82",
    "83",
    "84",
    "85",
    "86",
    "87",
    "88",
    "89",
    "91",
    "92",
    "93",
    "94",
    "95",
    "96",
    "97",
    "98",
    "99",
}
_BRAZILIAN_LOCAL_NUMBER = re.compile(r"(?:[2-5][0-9]{7}|9[0-9]{8})")


def normalize_brazilian_phone(phone_number: str) -> str:
    """Validate E.164 digits for Brazil and return the canonical + prefixed form."""
    if (
        not phone_number.isascii()
        or not phone_number.startswith("55")
        or len(phone_number) not in {12, 13}
        or phone_number[2:4] not in _BRAZILIAN_DDDS
        or not _BRAZILIAN_LOCAL_NUMBER.fullmatch(phone_number[4:])
    ):
        raise ValueError("Phone number must be Brazilian E.164 digits")
    return f"+{phone_number}"
