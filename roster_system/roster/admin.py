from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    CustomUser,
    Department,
    Staff,
    Shift,
    Roster,
    Schedule,
    LeaveRequest,
    CallSchedule,
    DutySchedule,
    SchedulingTemplate,
    SchedulingInstruction,
    SchedulingRule,
)


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = [
        "mobile_number",
        "first_name",
        "last_name",
        "email",
        "is_staff",
        "is_active",
    ]
    list_filter = ["is_staff", "is_active"]
    search_fields = ["mobile_number", "first_name", "last_name", "email"]
    ordering = ["mobile_number"]

    fieldsets = (
        (None, {"fields": ("mobile_number", "password")}),
        ("Personal Info", {"fields": ("first_name", "last_name", "email")}),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "mobile_number",
                    "first_name",
                    "last_name",
                    "email",
                    "password1",
                    "password2",
                    "is_staff",
                    "is_active",
                ),
            },
        ),
    )


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ["name", "description"]
    search_fields = ["name"]


@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = [
        "first_name",
        "last_name",
        "email",
        "role",
        "department",
        "is_active",
    ]
    list_filter = ["role", "department", "is_active"]
    search_fields = ["first_name", "last_name", "email"]
    ordering = ["last_name", "first_name"]


@admin.register(Shift)
class ShiftAdmin(admin.ModelAdmin):
    list_display = ["name", "shift_type", "start_time", "end_time", "duration_hours"]
    list_filter = ["shift_type"]
    ordering = ["start_time"]


@admin.register(Roster)
class RosterAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "department",
        "start_date",
        "end_date",
        "is_active",
        "created_at",
    ]
    list_filter = ["department", "is_active"]
    search_fields = ["name"]
    ordering = ["-created_at"]


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ["staff", "shift", "date", "roster", "status"]
    list_filter = ["status", "shift", "roster"]
    search_fields = ["staff__first_name", "staff__last_name", "roster__name"]
    date_hierarchy = "date"
    ordering = ["date", "shift__start_time"]


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ["staff", "start_date", "end_date", "status", "created_at"]
    list_filter = ["status", "staff__department"]
    search_fields = ["staff__first_name", "staff__last_name"]
    date_hierarchy = "start_date"
    ordering = ["-created_at"]


@admin.register(CallSchedule)
class CallScheduleAdmin(admin.ModelAdmin):
    list_display = ["staff", "roster", "date", "day_of_week", "call_type"]
    list_filter = ["call_type", "roster"]
    search_fields = ["staff__first_name", "staff__last_name"]
    date_hierarchy = "date"
    ordering = ["date", "call_type"]


@admin.register(DutySchedule)
class DutyScheduleAdmin(admin.ModelAdmin):
    list_display = ["staff", "roster", "date", "day_of_week", "shift_code"]
    list_filter = ["shift_code", "roster"]
    search_fields = ["staff__first_name", "staff__last_name"]
    date_hierarchy = "date"
    ordering = ["date"]


@admin.register(SchedulingTemplate)
class SchedulingTemplateAdmin(admin.ModelAdmin):
    list_display = ["name", "department", "is_active", "created_at"]
    list_filter = ["department", "is_active"]
    search_fields = ["name"]
    ordering = ["-created_at"]


@admin.register(SchedulingInstruction)
class SchedulingInstructionAdmin(admin.ModelAdmin):
    list_display = [
        "title",
        "roster",
        "instruction_type",
        "priority",
        "is_active",
        "created_at",
    ]
    list_filter = ["instruction_type", "priority", "is_active", "roster"]
    search_fields = ["title", "roster__name"]
    ordering = ["-priority", "-created_at"]


@admin.register(SchedulingRule)
class SchedulingRuleAdmin(admin.ModelAdmin):
    list_display = ["instruction", "rule_type", "weight"]
    list_filter = ["rule_type", "instruction"]
    ordering = ["instruction", "-weight"]
