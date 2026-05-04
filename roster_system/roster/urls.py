from django.urls import path
from . import views
from . import auth_views

app_name = "roster"

urlpatterns = [
    # Authentication
    path("accounts/login/", auth_views.custom_login, name="login"),
    path("accounts/logout/", auth_views.custom_logout, name="logout"),
    path("accounts/register/", auth_views.register, name="register"),
    # Dashboard
    path("", views.dashboard, name="dashboard"),
    # Rosters
    path("rosters/", views.roster_list, name="roster_list"),
    path("rosters/create/", views.create_roster, name="create_roster"),
    path("rosters/<int:pk>/", views.roster_detail, name="roster_detail"),
    path("rosters/<int:pk>/edit/", views.edit_roster, name="edit_roster"),
    path("rosters/<int:pk>/delete/", views.delete_roster, name="delete_roster"),
    path(
        "rosters/<int:pk>/excel-format/",
        views.roster_excel_format_detail,
        name="roster_excel_format_detail",
    ),
    path(
        "rosters/<int:pk>/export/",
        views.export_roster_excel,
        name="export_roster_excel",
    ),
    path(
        "rosters/<int:pk>/export-excel-format/",
        views.export_excel_format,
        name="export_excel_format",
    ),
    path(
        "rosters/<int:pk>/bulk-schedule/",
        views.bulk_schedule_roster,
        name="bulk_schedule_roster",
    ),
    # Scheduling Instructions
    path(
        "rosters/<int:roster_pk>/instructions/",
        views.scheduling_instructions,
        name="scheduling_instructions",
    ),
    path(
        "rosters/<int:roster_pk>/instructions/add/",
        views.add_scheduling_instruction,
        name="add_scheduling_instruction",
    ),
    path(
        "rosters/<int:roster_pk>/instructions/apply/",
        views.apply_scheduling_instructions,
        name="apply_scheduling_instructions",
    ),
    # Staff
    path("staff/", views.staff_list, name="staff_list"),
    path("staff/create/", views.create_staff, name="create_staff"),
    path("staff/<int:pk>/edit/", views.edit_staff, name="edit_staff"),
    path("staff/<int:pk>/delete/", views.delete_staff, name="delete_staff"),
    path("staff/<int:pk>/schedule/", views.staff_schedule, name="staff_schedule"),
    # Schedules
    path("schedules/<int:pk>/update/", views.update_schedule, name="update_schedule"),
    path(
        "rosters/<int:roster_pk>/schedules/create/",
        views.create_schedule,
        name="create_schedule",
    ),
    path("schedules/<int:pk>/delete/", views.delete_schedule, name="delete_schedule"),
    # Leave Requests
    path("leave-requests/", views.leave_requests, name="leave_requests"),
    path(
        "leave-requests/create/",
        views.create_leave_request,
        name="create_leave_request",
    ),
    path(
        "leave-requests/<int:pk>/approve/",
        views.approve_leave_request,
        name="approve_leave_request",
    ),
    path(
        "leave-requests/<int:pk>/reject/",
        views.reject_leave_request,
        name="reject_leave_request",
    ),
    # Templates
    path("templates/", views.scheduling_templates, name="scheduling_templates"),
    path(
        "templates/create/",
        views.create_scheduling_template,
        name="create_scheduling_template",
    ),
    path(
        "templates/<int:pk>/edit/",
        views.edit_scheduling_template,
        name="edit_scheduling_template",
    ),
    path(
        "templates/<int:pk>/delete/",
        views.delete_scheduling_template,
        name="delete_scheduling_template",
    ),
    path(
        "templates/<int:template_pk>/apply/<int:roster_pk>/",
        views.apply_template,
        name="apply_template",
    ),
    # Instructions
    path(
        "instructions/<int:instruction_pk>/delete/",
        views.delete_scheduling_instruction,
        name="delete_scheduling_instruction",
    ),
    # Import Excel
    path("import-excel/", views.import_excel, name="import_excel"),
]
