from django.contrib import admin
from .models import reg_table, turftable


@admin.register(reg_table)
class UserAdmin(admin.ModelAdmin):
    list_display = ('name', 'eml', 'mob')
    search_fields = ('name', 'eml')


@admin.register(turftable)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('name', 'turf_type', 'booking_date', 'start_time', 'duration_hours', 'email')
    list_filter = ('turf_type', 'booking_date')
    search_fields = ('name', 'email')
