from django.contrib import admin
from .models import Department, Staff, Shift, Roster, Schedule, LeaveRequest

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']
    search_fields = ['name']

@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ['first_name', 'last_name', 'email', 'role', 'department', 'is_active']
    list_filter = ['role', 'department', 'is_active']
    search_fields = ['first_name', 'last_name', 'email']
    ordering = ['last_name', 'first_name']

@admin.register(Shift)
class ShiftAdmin(admin.ModelAdmin):
    list_display = ['name', 'shift_type', 'start_time', 'end_time', 'duration_hours']
    list_filter = ['shift_type']
    ordering = ['start_time']

@admin.register(Roster)
class RosterAdmin(admin.ModelAdmin):
    list_display = ['name', 'department', 'start_date', 'end_date', 'is_active', 'created_at']
    list_filter = ['department', 'is_active']
    search_fields = ['name']
    ordering = ['-created_at']

@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ['staff', 'shift', 'date', 'roster', 'status']
    list_filter = ['status', 'shift', 'roster']
    search_fields = ['staff__first_name', 'staff__last_name', 'roster__name']
    date_hierarchy = 'date'
    ordering = ['date', 'shift__start_time']

@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ['staff', 'start_date', 'end_date', 'status', 'created_at']
    list_filter = ['status', 'staff__department']
    search_fields = ['staff__first_name', 'staff__last_name']
    date_hierarchy = 'start_date'
    ordering = ['-created_at']
