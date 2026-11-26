from django.contrib import admin
from .models import Activity


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ('title', 'city', 'starts_at', 'capacity', 'published')
    list_filter = ('published', 'city')
    search_fields = ('title', 'city', 'place')

    def get_queryset(self, request):
        records = super().get_queryset(request)
        return records if request.user.is_superuser else records.filter(organizer=request.user)

    def save_model(self, request, obj, form, change):
        if not change or not request.user.is_superuser:
            obj.organizer = request.user
        super().save_model(request, obj, form, change)

    def get_exclude(self, request, obj=None):
        return () if request.user.is_superuser else ('organizer',)
