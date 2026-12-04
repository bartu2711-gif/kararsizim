import json

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ratelimit.limiter import client_ip, hit

from . import services
from .forms import PollForm
from .models import MAX_OPTIONS, MIN_OPTIONS, Option, Poll

PAGE_SIZE = 15
SORTS = {"new", "popular"}


def poll_list(request):
    sort = request.GET.get("sort", "new")
    if sort not in SORTS:
        sort = "new"

    options_with_counts = Option.objects.annotate(vote_count=Count("votes")).order_by("position")
    polls = (
        Poll.objects.select_related("author")
        .prefetch_related(Prefetch("options", queryset=options_with_counts))
        .annotate(total_votes=Count("votes"))
    )
    if sort == "popular":
        polls = polls.order_by("-total_votes", "-created_at", "-id")
    else:
        polls = polls.order_by("-created_at", "-id")

    page = Paginator(polls, PAGE_SIZE).get_page(request.GET.get("page"))
    for poll in page:
        for option in poll.options.all():
            option.percent = services.percent(option.vote_count, poll.total_votes)
    return render(request, "polls/list.html", {"page": page, "sort": sort})


def poll_detail(request, pk):
    poll = get_object_or_404(Poll.objects.select_related("author"), pk=pk)
    chosen_option_id = services.member_vote_option_id(poll, request.user)
    results = services.get_results(poll, chosen_option_id)
    return render(
        request,
        "polls/detail.html",
        {"poll": poll, "results": results, "chosen_option_id": chosen_option_id},
    )


def _error(message, status):
    return JsonResponse({"error": message}, status=status)


@require_POST
def poll_vote(request, pk):
    """JSON endpoint: body {"option_id": 12} → current results. CSRF-protected; works without login."""
    poll = Poll.objects.filter(pk=pk).first()
    if poll is None:
        return _error("Anket bulunamadı.", 404)

    try:
        payload = json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError):
        return _error("Geçersiz istek.", 400)
    if not isinstance(payload, dict):
        return _error("Geçersiz istek.", 400)

    limit, window = settings.RATE_LIMITS["vote"]
    if not hit("vote", f"{client_ip(request)}|{poll.pk}", limit, window):
        return _error("Çok fazla oy denemesi yaptın. Lütfen daha sonra tekrar dene.", 429)

    try:
        option = services.cast_vote(poll, payload.get("option_id"), request.user)
    except services.InvalidOption:
        return _error("Geçersiz seçenek.", 400)
    except services.AlreadyVoted:
        return _error("Bu ankete zaten oy verdin.", 409)

    return JsonResponse(services.get_results(poll, option.pk))


@require_POST
@login_required
def poll_delete(request, pk):
    """Only the poll's author may delete it (moderators use the admin)."""
    poll = get_object_or_404(Poll, pk=pk)
    if poll.author_id != request.user.pk:
        raise PermissionDenied
    poll.delete()
    return redirect("polls:list")


@login_required
def poll_create(request):
    if request.method == "POST":
        form = PollForm(request.POST)
        if form.is_valid():
            poll = services.create_poll(
                request.user, form.cleaned_data["question"], form.cleaned_data["options"]
            )
            return redirect(poll)
    else:
        form = PollForm()

    return render(
        request,
        "polls/create.html",
        {"form": form, "min_options": MIN_OPTIONS, "max_options": MAX_OPTIONS},
    )
