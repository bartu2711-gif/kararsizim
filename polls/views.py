from django.contrib.auth import get_user_model
from django.shortcuts import render


def home(request):
    """Temporary Faz 0 home page: proves the database connection works."""
    try:
        user_count = get_user_model().objects.count()
        db_ok = True
    except Exception:
        user_count = None
        db_ok = False
    return render(request, "polls/home.html", {"user_count": user_count, "db_ok": db_ok})
