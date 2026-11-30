from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from . import services
from .forms import PollForm
from .models import MAX_OPTIONS, MIN_OPTIONS, Poll

PAGE_SIZE = 15
SORTS = {"new", "popular"}


def poll_list(request):
    sort = request.GET.get("sort", "new")
    if sort not in SORTS:
        sort = "new"

    polls = Poll.objects.select_related("author").prefetch_related("options")
    # "popular" orders by total votes once votes exist (Faz 3); until then it matches "new".
    polls = polls.order_by("-created_at", "-id")

    page = Paginator(polls, PAGE_SIZE).get_page(request.GET.get("page"))
    return render(request, "polls/list.html", {"page": page, "sort": sort})


def poll_detail(request, pk):
    poll = get_object_or_404(Poll.objects.select_related("author").prefetch_related("options"), pk=pk)
    return render(request, "polls/detail.html", {"poll": poll})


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
