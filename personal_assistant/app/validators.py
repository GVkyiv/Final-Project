from __future__ import annotations

import re

from .utils import DATE_FORMAT, parse_date

PHONE_PATTERN = re.compile(r"^\+?[0-9\-\s\(\)]{7,20}$")
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validate_required(value: str, field_name: str) -> str:
    prepared = value.strip()
    if not prepared:
        raise ValueError(f"{field_name} is required.")
    return prepared


def validate_phone(phone: str) -> str:
    prepared = phone.strip()
    if not PHONE_PATTERN.fullmatch(prepared):
        raise ValueError(f"Invalid phone number: {phone}")
    return prepared


def validate_email(email: str) -> str:
    prepared = email.strip()
    if not EMAIL_PATTERN.fullmatch(prepared):
        raise ValueError(f"Invalid email: {email}")
    return prepared


def validate_birthday(birthday: str) -> str:
    prepared = birthday.strip()
    try:
        parse_date(prepared)
    except ValueError as exc:
        raise ValueError(f"Invalid birthday format: {birthday}. Use {DATE_FORMAT}.") from exc
    return prepared
