"""Poll business rules. The server is the single source of truth for validation."""

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import MAX_OPTIONS, MIN_OPTIONS, Option, Poll

QUESTION_MIN = 5
QUESTION_MAX = 200
OPTION_MAX = 100


def clean_question(question):
    question = (question or "").strip()
    if len(question) < QUESTION_MIN:
        raise ValidationError(f"Soru en az {QUESTION_MIN} karakter olmalı.")
    if len(question) > QUESTION_MAX:
        raise ValidationError(f"Soru en fazla {QUESTION_MAX} karakter olabilir.")
    return question


def clean_options(options):
    """Strip, drop empty entries, then check count, length and case-insensitive duplicates."""
    cleaned = [text.strip() for text in (options or []) if text and text.strip()]
    if len(cleaned) < MIN_OPTIONS:
        raise ValidationError(f"En az {MIN_OPTIONS} seçenek girmelisin.")
    if len(cleaned) > MAX_OPTIONS:
        raise ValidationError(f"En fazla {MAX_OPTIONS} seçenek ekleyebilirsin.")
    for text in cleaned:
        if len(text) > OPTION_MAX:
            raise ValidationError(f"Her seçenek en fazla {OPTION_MAX} karakter olabilir.")
    seen = set()
    for text in cleaned:
        key = text.casefold()
        if key in seen:
            raise ValidationError(f"“{text}” seçeneği birden fazla kez yazılmış.")
        seen.add(key)
    return cleaned


def create_poll(author, question, options):
    question = clean_question(question)
    options = clean_options(options)
    with transaction.atomic():
        poll = Poll.objects.create(author=author, question=question)
        Option.objects.bulk_create(
            Option(poll=poll, text=text, position=position) for position, text in enumerate(options)
        )
    return poll
