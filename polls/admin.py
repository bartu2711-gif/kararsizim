from django.contrib import admin

from .models import MAX_OPTIONS, MIN_OPTIONS, Option, Poll


class OptionInline(admin.TabularInline):
    model = Option
    min_num = MIN_OPTIONS
    max_num = MAX_OPTIONS
    extra = 0
    fields = ("position", "text")
    ordering = ("position",)


@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    list_display = ("question", "author", "created_at")
    list_select_related = ("author",)
    search_fields = ("question", "author__username")
    date_hierarchy = "created_at"
    raw_id_fields = ("author",)
    inlines = [OptionInline]
