from django.contrib import admin
from django.utils import timezone
from .models import Activity


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ('title', 'city', 'starts_at', 'capacity', 'published', 'cancelled_at')
    actions = None
    readonly_fields = ('cancelled_at', 'cancellation_reason')

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.registrations.exists():
            return (*self.readonly_fields, 'starts_at', 'place', 'city', 'latitude', 'longitude', 'organizer')
        return self.readonly_fields

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and (
            obj is None or (not obj.published and not obj.registrations.exists())
        )

    def has_change_permission(self, request, obj=None):
        if obj and (obj.cancelled_at or (obj.published and obj.starts_at <= timezone.now())):
            return False
        return super().has_change_permission(request, obj)

    list_filter = ('published', 'city')
    search_fields = ('title', 'city', 'place')

    def get_queryset(self, request):
        records = super().get_queryset(request)
        return records if request.user.is_superuser else records.filter(organizer=request.user)

    def save_model(self, request, obj, form, change):
        if not obj.organizer_id or not request.user.is_superuser:
            obj.organizer = request.user
        super().save_model(request, obj, form, change)

    def get_exclude(self, request, obj=None):
        return () if request.user.is_superuser else ('organizer',)
