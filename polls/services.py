"""Poll business rules. The server is the single source of truth for validation."""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count

from .models import MAX_OPTIONS, MIN_OPTIONS, Option, Poll, Vote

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


class InvalidOption(Exception):
    """The option does not exist or belongs to another poll."""


class AlreadyVoted(Exception):
    """A member tried to vote twice on the same poll."""


def member_vote_option_id(poll, user):
    """The option a logged-in member voted for on this poll, or None."""
    if user is None or not user.is_authenticated:
        return None
    return Vote.objects.filter(poll=poll, user=user).values_list("option_id", flat=True).first()


def cast_vote(poll, option_id, user):
    """Record a vote. Members get one vote per poll; anonymous votes are stored with user=NULL."""
    try:
        option_id = int(option_id)
    except (TypeError, ValueError):
        raise InvalidOption
    option = Option.objects.filter(pk=option_id, poll=poll).first()
    if option is None:
        raise InvalidOption

    member = user if user is not None and user.is_authenticated else None
    if member is not None and Vote.objects.filter(poll=poll, user=member).exists():
        raise AlreadyVoted
    try:
        with transaction.atomic():
            Vote.objects.create(poll=poll, option=option, user=member)
    except IntegrityError:
        # Concurrent second vote by the same member hit the unique constraint.
        raise AlreadyVoted
    return option


def percent(votes, total):
    """Whole-number percentage, rounded on the server; 0 when there are no votes."""
    return round(votes * 100 / total) if total else 0


def get_results(poll, chosen_option_id=None):
    """Totals only — never who voted for what. Percentages are rounded server-side."""
    options = list(
        poll.options.annotate(vote_count=Count("votes")).order_by("position").values("id", "text", "vote_count")
    )
    total = sum(option["vote_count"] for option in options)
    return {
        "poll_id": poll.pk,
        "total_votes": total,
        "chosen_option_id": chosen_option_id,
        "options": [
            {
                "id": option["id"],
                "text": option["text"],
                "votes": option["vote_count"],
                "percent": percent(option["vote_count"], total),
            }
            for option in options
        ],
    }
