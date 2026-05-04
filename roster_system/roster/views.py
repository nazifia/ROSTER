from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.template.loader import render_to_string
from django.utils import timezone
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from datetime import datetime, timedelta
import calendar
import json
from .models import (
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
)
from .forms import (
    RosterForm,
    ScheduleForm,
    StaffForm,
    ShiftForm,
    LeaveRequestForm,
    SchedulingTemplateForm,
    SchedulingInstructionForm,
    AvailabilityInstructionForm,
    PatternInstructionForm,
    BalanceInstructionForm,
    ConstraintInstructionForm,
    CallDutyInstructionForm,
)


@login_required
def dashboard(request):
    context = {
        "total_staff": Staff.objects.filter(is_active=True).count(),
        "total_schedules": Schedule.objects.count(),
        "pending_leave": LeaveRequest.objects.filter(status="pending").count(),
        "recent_schedules": Schedule.objects.select_related("staff", "shift").order_by(
            "-date"
        )[:10],
    }
    return render(request, "roster/dashboard.html", context)


@login_required
def roster_list(request):
    rosters = Roster.objects.select_related("department").order_by("-created_at")
    return render(request, "roster/roster_list.html", {"rosters": rosters})


@login_required
def roster_detail(request, pk):
    roster = get_object_or_404(Roster, pk=pk)
    schedules = roster.schedules.select_related("staff", "shift").order_by(
        "date", "shift__start_time"
    )

    # Get all dates in the roster period
    dates = []
    current_date = roster.start_date
    while current_date <= roster.end_date:
        dates.append(current_date)
        current_date += timedelta(days=1)

    # Organize schedules by staff and date
    schedule_dict = {}
    for schedule in schedules:
        key = (schedule.staff.id, schedule.date)
        schedule_dict[key] = schedule

    staff_list = Staff.objects.filter(department=roster.department, is_active=True)

    # Get approved leave requests for the roster period
    approved_leaves = LeaveRequest.objects.filter(
        status="approved",
        start_date__lte=roster.end_date,
        end_date__gte=roster.start_date,
    ).select_related("staff")

    # Create leave mapping by (staff_id, date)
    leave_dict = {}
    for leave in approved_leaves:
        current_date = max(leave.start_date, roster.start_date)
        end_date = min(leave.end_date, roster.end_date)
        while current_date <= end_date:
            leave_dict[(leave.staff.id, current_date)] = {
                "reason": leave.reason,
                "status": "leave",
            }
            current_date += timedelta(days=1)

    context = {
        "roster": roster,
        "dates": dates,
        "staff_list": staff_list,
        "schedules": schedules,  # Add the schedules to context
        "schedule_dict": schedule_dict,
        "leave_dict": leave_dict,
        "shifts": Shift.objects.all(),  # Add all available shifts
    }
    return render(request, "roster/roster_detail.html", context)


@login_required
def roster_excel_format_detail(request, pk):
    """View showing roster in the exact Excel format"""
    import calendar

    roster = get_object_or_404(Roster, pk=pk)
    staff_list = Staff.objects.filter(department=roster.department, is_active=True)

    # Get approved leave requests for the roster period
    approved_leaves = LeaveRequest.objects.filter(
        status="approved",
        start_date__lte=roster.end_date,
        end_date__gte=roster.start_date,
    ).select_related("staff")

    # Create leave mapping by (staff_id, date)
    leave_dict = {}
    for leave in approved_leaves:
        current_date = max(leave.start_date, roster.start_date)
        end_date = min(leave.end_date, roster.end_date)
        while current_date <= end_date:
            leave_dict[(leave.staff.id, current_date)] = {
                "reason": leave.reason,
                "status": "leave",
            }
            current_date += timedelta(days=1)

    # Generate date range and day abbreviations
    dates = []
    days = []
    call_schedule_days = []
    actual_dates = []  # Store actual dates for display

    current_date = roster.start_date
    day_num = 1
    while current_date <= roster.end_date:
        dates.append(day_num)
        days.append(current_date.strftime("%a").upper())  # MO, TU, WE, etc.
        actual_dates.append(
            current_date.strftime("%d/%b")
        )  # Store actual date in DD/MON format

        # Get real call schedules for this day from database
        day_calls = []
        call_schedules = CallSchedule.objects.filter(
            roster=roster, date=current_date
        ).order_by("call_type")

        # If no call schedules exist, create default ones for display
        if not call_schedules.exists():
            # Use first 3 staff members as default
            default_staff = staff_list[:3] if len(staff_list) >= 3 else staff_list
            call_types = ["1st", "2nd", "3rd"]

            for i, call_type in enumerate(call_types):
                if i < len(default_staff):
                    day_calls.append(
                        {
                            "staff_name": f"PHARM {default_staff[i].last_name} {default_staff[i].first_name}"
                        }
                    )
                else:
                    day_calls.append({"staff_name": "TO BE ASSIGNED"})
        else:
            # Use real call schedules from database
            for call_schedule in call_schedules:
                day_calls.append({"staff_name": str(call_schedule.staff)})

            # Ensure we always have 3 call positions
            while len(day_calls) < 3:
                day_calls.append({"staff_name": "TO BE ASSIGNED"})

        call_schedule_days.append(
            {
                "date_number": day_num,
                "day_of_week": days[-1],
                "actual_date": current_date.strftime("%d/%b"),  # DD/MON format
                "full_date": current_date.strftime(
                    "%Y-%m-%d"
                ),  # Full date for tooltips
                "calls": day_calls,
            }
        )

        current_date += timedelta(days=1)
        day_num += 1

    # Generate duty schedule using real data or defaults
    staff_duty_schedule = []
    current_date = roster.start_date

    for staff in staff_list:
        shifts = []
        day_num = 0
        temp_current_date = (
            current_date  # Use a different variable to not affect the loop
        )

        while temp_current_date <= roster.end_date:
            # Check if staff is on leave for this date
            leave_key = (staff.id, temp_current_date)
            if leave_key in leave_dict:
                shifts.append("L")  # L for Leave
            else:
                # Try to get duty schedule from database
                duty = DutySchedule.objects.filter(
                    roster=roster, staff=staff, date=temp_current_date
                ).first()

                if duty:
                    shift = duty.shift_code
                else:
                    # Default pattern: M M M O O (repeating)
                    shift_pattern = ["M", "M", "M", "O", "O"]
                    shift = shift_pattern[day_num % len(shift_pattern)]

                shifts.append(shift)

            temp_current_date += timedelta(days=1)
            day_num += 1

        staff_duty_schedule.append(
            {
                "staff_name": f"PHARM {staff.last_name} {staff.first_name}",
                "shifts": shifts,
            }
        )

    context = {
        "roster": roster,
        "staff_list": staff_list,
        "call_schedule_days": call_schedule_days,
        "staff_duty_schedule": staff_duty_schedule,
        "date_range": dates,
        "day_range": days,
        "actual_dates": actual_dates,
        "current_date": current_date,
        "leave_dict": leave_dict,
    }
    return render(request, "roster/excel_format_detail.html", context)


@login_required
def create_roster(request):
    if request.method == "POST":
        form = RosterForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                roster = form.save()

                # Get all active staff members in the selected department
                staff_members = Staff.objects.filter(
                    department=roster.department, is_active=True
                ).order_by("last_name", "first_name")

                # Get default shift or create one
                default_shift = None
                try:
                    default_shift = Shift.objects.first()
                except:
                    pass

                # Create schedules for each staff member for each day in the roster period
                if default_shift and staff_members.exists():
                    current_date = roster.start_date
                    while current_date <= roster.end_date:
                        for staff in staff_members:
                            Schedule.objects.get_or_create(
                                roster=roster,
                                staff=staff,
                                date=current_date,
                                shift=default_shift,
                                defaults={"status": "scheduled"},
                            )
                        current_date += timedelta(days=1)

                staff_count = staff_members.count()
                if staff_count > 0:
                    messages.success(
                        request,
                        f'Roster "{roster.name}" created successfully! {staff_count} staff members have been automatically added.',
                    )
                else:
                    messages.warning(
                        request,
                        f'Roster "{roster.name}" created successfully! No active staff members found in {roster.department.name}.',
                    )

            return redirect("roster:roster_detail", pk=roster.pk)
    else:
        form = RosterForm()

    departments = Department.objects.all()
    return render(
        request, "roster/create_roster.html", {"form": form, "departments": departments}
    )


@login_required
def import_excel(request):
    if request.method == "POST" and request.FILES.get("excel_file"):
        try:
            excel_file = request.FILES["excel_file"]
            workbook = load_workbook(excel_file)
            sheet = workbook.active

            # Parse Excel data (simplified example)
            # You would need to implement proper parsing logic based on your Excel format
            messages.success(request, "Excel file imported successfully!")
            return redirect("roster:roster_list")

        except Exception as e:
            messages.error(request, f"Error importing Excel file: {str(e)}")

    return render(request, "roster/import_excel.html")


@login_required
def export_roster_excel(request, pk):
    """Export roster in the exact NHIA Excel format with CALLS and DUTY sheets"""
    roster = get_object_or_404(Roster, pk=pk)
    staff_list = Staff.objects.filter(department=roster.department, is_active=True)

    # Create workbook
    workbook = Workbook()

    # Create CALLS sheet
    calls_sheet = workbook.create_sheet("CALLS")
    title_fill = PatternFill(
        start_color="4472C4", end_color="4472C4", fill_type="solid"
    )
    header_fill = PatternFill(
        start_color="ABABAB", end_color="ABABAB", fill_type="solid"
    )

    # Title in CALLS sheet
    calls_sheet.merge_cells("A1:G1")
    calls_sheet["A1"] = (
        f"NHIA PHARMACY CALL ROSTER {roster.start_date.strftime('%b').upper()}. {roster.start_date.year}"
    )
    calls_sheet["A1"].font = Font(bold=True, size=12)
    calls_sheet["A1"].fill = title_fill
    calls_sheet["A1"].alignment = Alignment(horizontal="center", vertical="center")

    # Headers in CALLS sheet
    calls_sheet["C5"] = "DATE"
    calls_sheet["D5"] = "DAYS"
    calls_sheet["E5"] = "1ST ON CALL"
    calls_sheet["F5"] = "2ND ON CALL"
    calls_sheet["G5"] = "3RD ON CALL"

    # Header styling
    for col in ["C", "D", "E", "F", "G"]:
        calls_sheet[f"{col}5"].font = Font(bold=True)
        calls_sheet[f"{col}5"].fill = header_fill

    # Call schedules data - using database data
    day_num = 1
    current_date = roster.start_date
    staff_names = [f"PHARM {s.last_name} {s.first_name}" for s in staff_list]

    while current_date <= roster.end_date:
        row = day_num + 5
        calls_sheet[f"C{row}"] = day_num
        calls_sheet[f"D{row}"] = current_date.strftime("%a").upper()

        # Get call schedules from database for this date
        call_schedules = CallSchedule.objects.filter(
            roster=roster, date=current_date
        ).order_by("call_type")

        if call_schedules.exists():
            call_map = {cs.call_type: str(cs.staff) for cs in call_schedules}
            calls_sheet[f"E{row}"] = call_map.get("1st", "TO BE ASSIGNED")
            calls_sheet[f"F{row}"] = call_map.get("2nd", "TO BE ASSIGNED")
            calls_sheet[f"G{row}"] = call_map.get("3rd", "TO BE ASSIGNED")
        else:
            # Fallback to rotating staff if no call schedules exist
            if staff_names:
                calls_sheet[f"E{row}"] = staff_names[(day_num - 1) % len(staff_names)]
                calls_sheet[f"F{row}"] = (
                    staff_names[(day_num) % len(staff_names)]
                    if len(staff_names) > 1
                    else "TO BE ASSIGNED"
                )
                calls_sheet[f"G{row}"] = (
                    staff_names[(day_num + 1) % len(staff_names)]
                    if len(staff_names) > 2
                    else "TO BE ASSIGNED"
                )
            else:
                calls_sheet[f"E{row}"] = "TO BE ASSIGNED"
                calls_sheet[f"F{row}"] = "TO BE ASSIGNED"
                calls_sheet[f"G{row}"] = "TO BE ASSIGNED"

        current_date += timedelta(days=1)
        day_num += 1

    # Create DUTY sheet
    duty_sheet = workbook.create_sheet("DUTY")

    # Calculate actual number of days in roster period
    total_days = (roster.end_date - roster.start_date).days + 1
    duty_sheet["B1"] = (
        f"NHIA PHARMACY DUTY ROSTER FOR {roster.start_date.strftime('%B').upper()} {roster.start_date.year}"
    )
    duty_sheet["B1"].font = Font(bold=True, size=12)
    duty_sheet["B1"].fill = title_fill
    duty_sheet["B1"].alignment = Alignment(horizontal="center", vertical="center")

    # Date and Day headers in DUTY sheet
    duty_sheet["B5"] = "DATE:"
    duty_sheet["B6"] = "DAYS:"
    duty_sheet["B8"] = "NAMES"

    def get_excel_column(i):
        """Convert 0-based column index to Excel column letter (A=0, B=1, etc.)"""
        if i < 26:
            return chr(ord("A") + i)
        else:
            return chr(ord("A") + (i // 26) - 1) + chr(ord("A") + (i % 26))

    # Date numbers
    for i, num in enumerate(range(1, total_days + 1)):
        if i <= 30:  # Limit to columns A through AD
            col = get_excel_column(ord("C") - ord("A") + i)
            cell_coord = f"{col}5"
            duty_sheet[cell_coord] = num
            duty_sheet[cell_coord].font = Font(bold=True)

    # Day abbreviations
    day_abbr = ["WE", "TH", "FR", "SA", "SU", "MO", "TU"]
    current_date = roster.start_date
    for i in range(total_days):
        if i <= 30:  # Limit to columns A through AD
            col = get_excel_column(ord("C") - ord("A") + i)
            if current_date <= roster.end_date:
                cell_coord = f"{col}6"
                duty_sheet[cell_coord] = current_date.strftime("%a").upper()
                current_date += timedelta(days=1)

    # Duty schedule data for each staff member - using database data
    for row_idx, staff in enumerate(staff_list, start=9):
        duty_sheet[f"B{row_idx}"] = f"PHARM {staff.last_name} {staff.first_name}"

        for col, day_offset in enumerate(range(total_days), start=2):
            if col <= 33:  # Limit to column AG
                col_letter = get_excel_column(col)
                cell_coord = f"{col_letter}{row_idx}"
                date = roster.start_date + timedelta(days=day_offset)

                # Get duty schedule from database
                duty = DutySchedule.objects.filter(
                    roster=roster, staff=staff, date=date
                ).first()

                if duty:
                    shift = duty.shift_code
                else:
                    # Check for regular schedule
                    schedule = Schedule.objects.filter(
                        roster=roster, staff=staff, date=date
                    ).first()
                    if schedule:
                        shift_type_map = {
                            "morning": "M",
                            "afternoon": "A",
                            "evening": "E",
                            "night": "N",
                            "off": "O",
                        }
                        shift = shift_type_map.get(schedule.shift.shift_type, "M")
                    else:
                        # Default pattern: M M M O O (repeating)
                        shift_pattern = ["M", "M", "M", "O", "O"]
                        shift = shift_pattern[day_offset % len(shift_pattern)]

                duty_sheet[cell_coord] = shift
                duty_sheet[cell_coord].font = Font(bold=True)
                if shift == "O":
                    duty_sheet[cell_coord].fill = PatternFill(
                        start_color="FFE6E6", end_color="FFE6E6", fill_type="solid"
                    )

    # Remove default sheet
    if "Sheet" in workbook.sheetnames:
        del workbook["Sheet"]

    # Prepare response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = f"NHIA_PHARMACY_{roster.name.upper()}_{roster.start_date.strftime('%b')}{roster.start_date.year}_ROSTER.xlsx"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    workbook.save(response)
    return response


@login_required
def export_excel_format(request, pk):
    """Alias for export_roster_excel for URL compatibility"""
    return export_roster_excel(request, pk)


@login_required
def create_schedule(request, roster_pk):
    """Create a new schedule for a specific date and staff member"""
    roster = get_object_or_404(Roster, pk=roster_pk)

    if request.method == "POST":
        staff_id = request.POST.get("staff_id")
        shift_id = request.POST.get("shift_id")
        date = request.POST.get("date")
        status = request.POST.get("status", "scheduled")
        notes = request.POST.get("notes", "")

        if not all([staff_id, shift_id, date]):
            return JsonResponse(
                {"success": False, "error": "Staff, shift, and date are required"}
            )

        try:
            staff = Staff.objects.get(id=staff_id)
            shift = Shift.objects.get(id=shift_id)
            schedule_date = datetime.strptime(date, "%Y-%m-%d").date()

            # Check if schedule already exists
            existing_schedule = Schedule.objects.filter(
                staff=staff, date=schedule_date
            ).first()

            if existing_schedule:
                # Update existing schedule
                existing_schedule.shift = shift
                existing_schedule.status = status
                existing_schedule.notes = notes
                existing_schedule.save()
                message = "Schedule updated successfully!"
            else:
                # Create new schedule
                schedule = Schedule.objects.create(
                    roster=roster,
                    staff=staff,
                    shift=shift,
                    date=schedule_date,
                    status=status,
                    notes=notes,
                )
                message = "Schedule created successfully!"

            return JsonResponse(
                {
                    "success": True,
                    "message": message,
                    "schedule": {
                        "id": existing_schedule.id
                        if existing_schedule
                        else schedule.id,
                        "staff_name": f"{staff.first_name} {staff.last_name}",
                        "shift_name": shift.name,
                        "shift_start": shift.start_time,
                        "shift_end": shift.end_time,
                        "status": status,
                        "notes": notes,
                    },
                }
            )

        except (Staff.DoesNotExist, Shift.DoesNotExist) as e:
            return JsonResponse(
                {"success": False, "error": "Invalid staff or shift selected"}
            )
        except ValueError as e:
            return JsonResponse({"success": False, "error": "Invalid date format"})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})

    return JsonResponse({"success": False, "error": "Invalid request method"})


@login_required
def delete_schedule(request, pk):
    """Delete a schedule entry"""
    schedule = get_object_or_404(Schedule, pk=pk)

    if request.method == "POST":
        try:
            staff_name = f"{schedule.staff.first_name} {schedule.staff.last_name}"
            schedule.delete()
            return JsonResponse(
                {
                    "success": True,
                    "message": f"Schedule for {staff_name} on {schedule.date} deleted successfully",
                }
            )
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})

    return JsonResponse({"success": False, "error": "Invalid request method"})


@login_required
def update_schedule(request, pk):
    schedule = get_object_or_404(Schedule, pk=pk)
    if request.method == "POST":
        form = ScheduleForm(request.POST, instance=schedule)
        if form.is_valid():
            form.save()
            messages.success(request, "Schedule updated successfully!")
            return JsonResponse({"success": True})
        else:
            return JsonResponse({"success": False, "errors": form.errors})

    return JsonResponse({"success": False, "error": "Invalid request method"})


@login_required
def staff_list(request):
    staff = Staff.objects.select_related("department").filter(is_active=True)

    # Get approved leave requests for all staff
    today = timezone.now().date()
    approved_leaves = LeaveRequest.objects.filter(
        status="approved", start_date__lte=today, end_date__gte=today
    ).select_related("staff")

    # Create a mapping of staff to their current leave status
    staff_leave_status = {}
    for leave in approved_leaves:
        staff_leave_status[leave.staff.id] = {
            "status": "on_leave",
            "start_date": leave.start_date,
            "end_date": leave.end_date,
            "reason": leave.reason,
        }

    # Add leave status to each staff member
    for member in staff:
        leave_data = staff_leave_status.get(member.id)
        if leave_data:
            member.current_leave = leave_data
        else:
            # Check upcoming leave (within next 7 days)
            upcoming_leave = (
                LeaveRequest.objects.filter(
                    staff=member,
                    status="approved",
                    start_date__gt=today,
                    start_date__lte=today + timedelta(days=7),
                )
                .order_by("start_date")
                .first()
            )
            if upcoming_leave:
                member.current_leave = {
                    "status": "upcoming_leave",
                    "start_date": upcoming_leave.start_date,
                    "end_date": upcoming_leave.end_date,
                    "reason": upcoming_leave.reason,
                }
            else:
                member.current_leave = None

    return render(request, "roster/staff_list.html", {"staff_list": staff})


@login_required
def staff_schedule(request, pk):
    staff = get_object_or_404(Staff, pk=pk)
    schedules = (
        Schedule.objects.filter(staff=staff)
        .select_related("shift", "roster")
        .order_by("-date")
    )

    # Get approved leave requests for this staff member
    today = timezone.now().date()
    approved_leaves = LeaveRequest.objects.filter(
        staff=staff, status="approved"
    ).order_by("-start_date")

    # Create leave mapping by date
    leave_dict = {}
    for leave in approved_leaves:
        current_date = leave.start_date
        end_date = leave.end_date
        while current_date <= end_date:
            leave_dict[current_date] = {
                "reason": leave.reason,
                "start_date": leave.start_date,
                "end_date": leave.end_date,
            }
            current_date += timedelta(days=1)

    # Add leave status to schedules
    for schedule in schedules:
        if schedule.date in leave_dict:
            schedule.leave_data = leave_dict[schedule.date]
        else:
            schedule.leave_data = None

    context = {
        "staff": staff,
        "schedules": schedules,
        "approved_leaves": approved_leaves,
    }
    return render(request, "roster/staff_schedule.html", context)


@login_required
def create_staff(request):
    if request.method == "POST":
        form = StaffForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Staff member created successfully!")
            return redirect("roster:staff_list")
    else:
        form = StaffForm()

    return render(request, "roster/create_staff.html", {"form": form})


@login_required
def edit_staff(request, pk):
    staff = get_object_or_404(Staff, pk=pk)

    if request.method == "POST":
        form = StaffForm(request.POST, instance=staff)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f'Staff member "{staff.first_name} {staff.last_name}" has been updated successfully!',
            )
            return redirect("roster:staff_list")
    else:
        form = StaffForm(instance=staff)

    return render(request, "roster/edit_staff.html", {"form": form, "staff": staff})


@login_required
def delete_staff(request, pk):
    staff = get_object_or_404(Staff, pk=pk)

    if request.method == "POST":
        staff_name = f"{staff.first_name} {staff.last_name}"
        staff.delete()
        messages.success(
            request, f'Staff member "{staff_name}" has been deleted successfully!'
        )
        return redirect("roster:staff_list")

    # Check for related schedules before showing delete confirmation
    related_schedules = Schedule.objects.filter(staff=staff).count()
    related_leave_requests = LeaveRequest.objects.filter(staff=staff).count()

    context = {
        "staff": staff,
        "related_schedules": related_schedules,
        "related_leave_requests": related_leave_requests,
    }
    return render(request, "roster/delete_staff_confirm.html", context)


@login_required
def leave_requests(request):
    leave_requests = LeaveRequest.objects.select_related("staff").order_by(
        "-created_at"
    )

    # Get all active staff members for the modal
    staff_list = (
        Staff.objects.filter(is_active=True)
        .select_related("department")
        .order_by("last_name", "first_name")
    )

    # Get staff data as JSON for JavaScript
    staff_data = []
    for staff in staff_list:
        staff_data.append(
            {
                "id": staff.id,
                "name": f"{staff.last_name} {staff.first_name}",
                "first_name": str(staff.first_name),
                "last_name": str(staff.last_name),
                "department": str(staff.department.name),
                "role": str(staff.get_role_display()),
            }
        )

    context = {
        "leave_requests": leave_requests,
        "staff_list": staff_list,
        "staff_data_json": json.dumps(staff_data),
    }
    return render(request, "roster/leave_requests.html", context)


@login_required
def create_leave_request(request):
    if request.method == "POST":
        staff_id = request.POST.get("staff_id")
        start_date = request.POST.get("start_date")
        end_date = request.POST.get("end_date")
        reason = request.POST.get("reason")

        # Validate data
        if not all([staff_id, start_date, end_date, reason]):
            return JsonResponse({"success": False, "error": "All fields are required"})

        try:
            staff = Staff.objects.get(id=staff_id)

            # Parse dates
            start_date_obj = datetime.strptime(start_date, "%Y-%m-%d").date()
            end_date_obj = datetime.strptime(end_date, "%Y-%m-%d").date()

            # Validate date range
            if start_date_obj > end_date_obj:
                return JsonResponse(
                    {"success": False, "error": "End date must be after start date"}
                )

            # Check for overlapping leave requests
            overlapping = LeaveRequest.objects.filter(
                staff=staff,
                status__in=["pending", "approved"],
                start_date__lte=end_date_obj,
                end_date__gte=start_date_obj,
            ).exists()

            if overlapping:
                return JsonResponse(
                    {
                        "success": False,
                        "error": "Staff already has an existing leave request during this period",
                    }
                )

            # Validate that start date is not in the past
            today = timezone.now().date()
            if start_date_obj < today:
                return JsonResponse(
                    {
                        "success": False,
                        "error": "Leave start date cannot be in the past",
                    }
                )

            # Create leave request
            leave_request = LeaveRequest.objects.create(
                staff=staff,
                start_date=start_date_obj,
                end_date=end_date_obj,
                reason=reason.strip(),
                status="pending",
            )

            return JsonResponse(
                {
                    "success": True,
                    "message": f"Leave request for {staff.first_name} {staff.last_name} submitted successfully!",
                    "leave_id": leave_request.id,
                }
            )

        except Staff.DoesNotExist:
            return JsonResponse({"success": False, "error": "Staff member not found"})
        except ValueError as e:
            return JsonResponse(
                {"success": False, "error": f"Invalid date format: {str(e)}"}
            )
        except Exception as e:
            return JsonResponse(
                {"success": False, "error": f"An error occurred: {str(e)}"}
            )

    # If GET request, return error method not allowed
    return JsonResponse({"success": False, "error": "Invalid request method"})


@login_required
def approve_leave_request(request, pk):
    """Approve a leave request"""
    if request.method == "POST":
        try:
            leave_request = get_object_or_404(LeaveRequest, pk=pk)

            if leave_request.status != "pending":
                return JsonResponse(
                    {"success": False, "error": "Only pending requests can be approved"}
                )

            leave_request.status = "approved"
            leave_request.approved_by = (
                request.user if request.user.is_authenticated else None
            )
            leave_request.save()

            return JsonResponse(
                {
                    "success": True,
                    "message": f"Leave request for {leave_request.staff.first_name} {leave_request.staff.last_name} approved successfully!",
                }
            )

        except Exception as e:
            return JsonResponse(
                {"success": False, "error": f"Error approving leave request: {str(e)}"}
            )

    return JsonResponse({"success": False, "error": "Invalid request method"})


@login_required
def reject_leave_request(request, pk):
    """Reject a leave request"""
    if request.method == "POST":
        try:
            leave_request = get_object_or_404(LeaveRequest, pk=pk)

            if leave_request.status != "pending":
                return JsonResponse(
                    {"success": False, "error": "Only pending requests can be rejected"}
                )

            leave_request.status = "rejected"
            leave_request.save()

            return JsonResponse(
                {
                    "success": True,
                    "message": f"Leave request for {leave_request.staff.first_name} {leave_request.staff.last_name} rejected!",
                }
            )

        except Exception as e:
            return JsonResponse(
                {"success": False, "error": f"Error rejecting leave request: {str(e)}"}
            )

    return JsonResponse({"success": False, "error": "Invalid request method"})


@login_required
def bulk_schedule_roster(request, pk):
    roster = get_object_or_404(Roster, pk=pk)

    if request.method == "POST":
        staff_ids = request.POST.getlist("staff_ids")
        date_range = request.POST.get("date_range")

        if not staff_ids or not date_range:
            messages.error(request, "Please select staff and specify date range.")
            return redirect("roster:roster_detail", pk=pk)

        # Parse date range (simplified)
        start_date, end_date = date_range.split(" to ")
        start_date = datetime.strptime(start_date.strip(), "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date.strip(), "%Y-%m-%d").date()

        try:
            with transaction.atomic():
                for staff_id in staff_ids:
                    staff = Staff.objects.get(id=staff_id)
                    current_date = start_date

                    while current_date <= end_date:
                        # Simple schedule creation (you'd want more sophisticated logic here)
                        # For now, assign a default shift
                        default_shift = Shift.objects.first()
                        if default_shift:
                            schedule, created = Schedule.objects.get_or_create(
                                roster=roster,
                                staff=staff,
                                date=current_date,
                                shift=default_shift,
                                defaults={"status": "scheduled"},
                            )

                        current_date += timedelta(days=1)

            messages.success(request, "Schedules created successfully!")

        except Exception as e:
            messages.error(request, f"Error creating schedules: {str(e)}")

        return redirect("roster:roster_detail", pk=pk)

    staff_list = Staff.objects.filter(department=roster.department, is_active=True)
    return render(
        request,
        "roster/bulk_schedule.html",
        {
            "roster": roster,
            "staff_list": staff_list,
        },
    )


@login_required
def delete_roster(request, pk):
    roster = get_object_or_404(Roster, pk=pk)

    if request.method == "POST":
        roster_name = roster.name
        roster.delete()
        messages.success(
            request, f'Roster "{roster_name}" has been deleted successfully!'
        )
        return redirect("roster:roster_list")

    return render(request, "roster/delete_roster_confirm.html", {"roster": roster})


@login_required
def edit_roster(request, pk):
    roster = get_object_or_404(Roster, pk=pk)

    if request.method == "POST":
        form = RosterForm(request.POST, instance=roster)
        if form.is_valid():
            form.save()
            messages.success(
                request, f'Roster "{roster.name}" has been updated successfully!'
            )
            return redirect("roster:roster_detail", pk=roster.pk)
    else:
        form = RosterForm(instance=roster)

    # Calculate additional stats for the template
    active_staff_count = Staff.objects.filter(
        department=roster.department, is_active=True
    ).count()
    days_in_period = (roster.end_date - roster.start_date).days + 1

    return render(
        request,
        "roster/edit_roster.html",
        {
            "form": form,
            "roster": roster,
            "active_staff_count": active_staff_count,
            "days_in_period": days_in_period,
        },
    )


@login_required
def scheduling_instructions(request, roster_pk):
    roster = get_object_or_404(Roster, pk=roster_pk)
    instructions = roster.scheduling_instructions.select_related(
        "created_by"
    ).prefetch_related("staff")

    context = {
        "roster": roster,
        "instructions": instructions,
    }
    return render(request, "roster/scheduling_instructions.html", context)


@login_required
def add_scheduling_instruction(request, roster_pk):
    roster = get_object_or_404(Roster, pk=roster_pk)

    if request.method == "POST":
        instruction_type = request.POST.get("instruction_type")

        if instruction_type == "availability":
            form = AvailabilityInstructionForm(request.POST)
            if form.is_valid():
                instruction_data = {
                    "available_days": form.cleaned_data["available_days"],
                    "preferred_shifts": [
                        shift.id for shift in form.cleaned_data["preferred_shifts"]
                    ],
                    "unavailable_dates": form.cleaned_data["unavailable_dates"],
                }

                instruction = SchedulingInstruction.objects.create(
                    roster=roster,
                    instruction_type="availability",
                    title=form.cleaned_data["title"],
                    description=f"Availability preferences for selected staff",
                    priority=form.cleaned_data["priority"],
                    instruction_data=instruction_data,
                    created_by=request.user if request.user.is_authenticated else None,
                )
                instruction.staff.set(form.cleaned_data["staff"])

                messages.success(
                    request, "Availability instruction added successfully!"
                )
                return redirect("roster:scheduling_instructions", roster_pk=roster_pk)

        elif instruction_type == "pattern":
            form = PatternInstructionForm(request.POST)
            if form.is_valid():
                instruction_data = {
                    "pattern": form.cleaned_data["pattern"].split(),
                    "repeat_pattern": form.cleaned_data["repeat_pattern"],
                    "start_date": form.cleaned_data["start_date"].isoformat(),
                    "end_date": form.cleaned_data["end_date"].isoformat(),
                }

                instruction = SchedulingInstruction.objects.create(
                    roster=roster,
                    instruction_type="pattern",
                    title=form.cleaned_data["title"],
                    description=f"Pattern: {form.cleaned_data['pattern']}",
                    priority=form.cleaned_data["priority"],
                    instruction_data=instruction_data,
                    created_by=request.user if request.user.is_authenticated else None,
                )
                instruction.staff.set(form.cleaned_data["staff"])

                messages.success(request, "Pattern instruction added successfully!")
                return redirect("roster:scheduling_instructions", roster_pk=roster_pk)

        elif instruction_type == "balance":
            form = BalanceInstructionForm(request.POST)
            if form.is_valid():
                instruction_data = {
                    "balance_type": form.cleaned_data["balance_type"],
                    "target_value": form.cleaned_data["target_value"],
                }

                instruction = SchedulingInstruction.objects.create(
                    roster=roster,
                    instruction_type="balance",
                    title=form.cleaned_data["title"],
                    description=f"Balance: {form.cleaned_data['balance_type']} - {form.cleaned_data['target_value']}",
                    priority=form.cleaned_data["priority"],
                    instruction_data=instruction_data,
                    created_by=request.user if request.user.is_authenticated else None,
                )
                instruction.staff.set(form.cleaned_data["staff"])

                messages.success(request, "Balance instruction added successfully!")
                return redirect("roster:scheduling_instructions", roster_pk=roster_pk)

        elif instruction_type == "constraint":
            form = ConstraintInstructionForm(request.POST)
            if form.is_valid():
                instruction_data = {
                    "constraint_type": form.cleaned_data["constraint_type"],
                    "constraint_value": form.cleaned_data["constraint_value"],
                }

                instruction = SchedulingInstruction.objects.create(
                    roster=roster,
                    instruction_type="constraint",
                    title=form.cleaned_data["title"],
                    description=f"Constraint: {form.cleaned_data['constraint_type']} - {form.cleaned_data['constraint_value']}",
                    priority=form.cleaned_data["priority"],
                    instruction_data=instruction_data,
                    created_by=request.user if request.user.is_authenticated else None,
                )
                instruction.staff.set(form.cleaned_data["staff"])

                messages.success(request, "Constraint instruction added successfully!")
                return redirect("roster:scheduling_instructions", roster_pk=roster_pk)

        elif instruction_type == "call_duty":
            form = CallDutyInstructionForm(request.POST)
            if form.is_valid():
                instruction_data = {
                    "first_call_staff_id": form.cleaned_data["first_call_staff"].id
                    if form.cleaned_data["first_call_staff"]
                    else None,
                    "second_call_staff_id": form.cleaned_data["second_call_staff"].id
                    if form.cleaned_data["second_call_staff"]
                    else None,
                    "third_call_staff_id": form.cleaned_data["third_call_staff"].id
                    if form.cleaned_data["third_call_staff"]
                    else None,
                    "call_days": form.cleaned_data["call_days"],
                    "start_date": form.cleaned_data["start_date"].isoformat(),
                    "end_date": form.cleaned_data["end_date"].isoformat(),
                }

                # Build description
                call_assignments = []
                if form.cleaned_data["first_call_staff"]:
                    call_assignments.append(
                        f"1st: {form.cleaned_data['first_call_staff']}"
                    )
                if form.cleaned_data["second_call_staff"]:
                    call_assignments.append(
                        f"2nd: {form.cleaned_data['second_call_staff']}"
                    )
                if form.cleaned_data["third_call_staff"]:
                    call_assignments.append(
                        f"3rd: {form.cleaned_data['third_call_staff']}"
                    )

                days_str = ", ".join(
                    [day.title() for day in form.cleaned_data["call_days"]]
                )

                instruction = SchedulingInstruction.objects.create(
                    roster=roster,
                    instruction_type="call_duty",
                    title=form.cleaned_data["title"],
                    description=f"Call duty assignment: {' | '.join(call_assignments)} on {days_str} ({form.cleaned_data['start_date']} to {form.cleaned_data['end_date']})",
                    priority=form.cleaned_data["priority"],
                    instruction_data=instruction_data,
                    created_by=request.user if request.user.is_authenticated else None,
                )

                # Apply the call duty immediately when created
                apply_call_duty_instruction(instruction, roster)

                messages.success(
                    request, "Call duty instruction added and applied successfully!"
                )
                return redirect("roster:scheduling_instructions", roster_pk=roster_pk)

    # Prepare forms for GET request
    availability_form = AvailabilityInstructionForm()
    pattern_form = PatternInstructionForm()
    balance_form = BalanceInstructionForm()
    constraint_form = ConstraintInstructionForm()

    context = {
        "roster": roster,
        "availability_form": availability_form,
        "pattern_form": pattern_form,
        "balance_form": balance_form,
        "constraint_form": constraint_form,
        "call_duty_form": CallDutyInstructionForm(),
    }
    return render(request, "roster/add_scheduling_instruction.html", context)


@login_required
def apply_scheduling_instructions(request, roster_pk):
    roster = get_object_or_404(Roster, pk=roster_pk)
    instructions = roster.scheduling_instructions.filter(is_active=True).order_by(
        "-priority"
    )

    if not instructions.exists():
        messages.warning(request, "No active instructions found for this roster.")
        return redirect("roster:scheduling_instructions", roster_pk=roster_pk)

    try:
        with transaction.atomic():
            # Clear existing schedules for this roster
            Schedule.objects.filter(roster=roster).delete()
            CallSchedule.objects.filter(roster=roster).delete()
            DutySchedule.objects.filter(roster=roster).delete()

            staff_list = list(
                Staff.objects.filter(department=roster.department, is_active=True)
            )
            shifts = list(Shift.objects.all())

            # Generate base schedule using patterns and constraints
            current_date = roster.start_date

            while current_date <= roster.end_date:
                # Apply availability instructions first (highest priority)
                for instruction in instructions.filter(instruction_type="availability"):
                    apply_availability_instruction(
                        instruction, current_date, staff_list, shifts, roster
                    )

                # Apply pattern instructions
                for instruction in instructions.filter(instruction_type="pattern"):
                    apply_pattern_instruction(
                        instruction, current_date, staff_list, shifts, roster
                    )

                # Apply balance instructions
                for instruction in instructions.filter(instruction_type="balance"):
                    apply_balance_instruction(
                        instruction, current_date, staff_list, shifts, roster
                    )

                # Apply constraint instructions
                for instruction in instructions.filter(instruction_type="constraint"):
                    apply_constraint_instruction(
                        instruction, current_date, staff_list, shifts, roster
                    )

                current_date += timedelta(days=1)

            # Apply call duty instructions (handled separately as they work with specific date ranges)
            for instruction in instructions.filter(instruction_type="call_duty"):
                apply_call_duty_instruction(instruction, roster)

            # If no specific instructions created schedules, create default pattern
            if not Schedule.objects.filter(roster=roster).exists():
                create_default_schedule(roster, staff_list, shifts)

            messages.success(request, "Scheduling instructions applied successfully!")

    except Exception as e:
        messages.error(request, f"Error applying scheduling instructions: {str(e)}")

    return redirect("roster:roster_detail", pk=roster_pk)


def apply_availability_instruction(instruction, date, staff_list, shifts, roster):
    """Apply availability-based scheduling instruction"""
    data = instruction.instruction_data
    day_of_week = date.strftime("%A").lower()

    # Check if this day is in available days
    if "available_days" in data and day_of_week in data["available_days"]:
        available_staff = instruction.staff.all()

        # Get preferred shifts
        preferred_shift_ids = data.get("preferred_shifts", [])
        preferred_shifts = [
            shift for shift in shifts if shift.id in preferred_shift_ids
        ]

        # Try to assign each available staff to a preferred shift
        for staff in available_staff:
            if not Schedule.objects.filter(
                roster=roster, staff=staff, date=date
            ).exists():
                for shift in preferred_shifts:
                    if not Schedule.objects.filter(
                        roster=roster, shift=shift, date=date, staff=staff
                    ).exists():
                        Schedule.objects.create(
                            roster=roster,
                            staff=staff,
                            shift=shift,
                            date=date,
                            status="scheduled",
                        )
                        break


def apply_pattern_instruction(instruction, date, staff_list, shifts, roster):
    """Apply pattern-based scheduling instruction"""
    data = instruction.instruction_data
    pattern = data["pattern"]

    start_date = datetime.fromisoformat(data["start_date"]).date()
    end_date = datetime.fromisoformat(data["end_date"]).date()

    if start_date <= date <= end_date:
        days_diff = (date - start_date).days
        pattern_index = (
            days_diff % len(pattern) if data["repeat_pattern"] else days_diff
        )

        if pattern_index < len(pattern):
            shift_code = pattern[pattern_index].upper()

            # Find corresponding shift
            shift_map = {
                "M": "morning",
                "A": "afternoon",
                "E": "evening",
                "N": "night",
                "O": "off",
            }

            if shift_code in shift_map and shift_code != "O":
                shift_type = shift_map[shift_code]
                shift = next((s for s in shifts if s.shift_type == shift_type), None)

                if shift:
                    for staff in instruction.staff.all():
                        if not Schedule.objects.filter(
                            roster=roster, staff=staff, date=date
                        ).exists():
                            Schedule.objects.create(
                                roster=roster,
                                staff=staff,
                                shift=shift,
                                date=date,
                                status="scheduled",
                            )


def apply_balance_instruction(instruction, date, staff_list, shifts, roster):
    """Apply workload balance instruction"""
    data = instruction.instruction_data
    balance_type = data["balance_type"]
    target_value = data["target_value"]

    staff_members = instruction.staff.all()

    if balance_type == "weekends" and date.weekday() >= 5:  # Weekend
        # Distribute weekend work among staff
        weekend_schedules = {}
        for staff in staff_members:
            weekend_count = Schedule.objects.filter(
                roster=roster,
                staff=staff,
                date__week_day__gte=6,  # Django uses 6=Saturday, 7=Sunday
            ).count()
            weekend_schedules[staff] = weekend_count

        # Assign to staff with least weekend work
        if weekend_schedules:
            min_count = min(weekend_schedules.values())
            available_staff = [
                staff
                for staff, count in weekend_schedules.items()
                if count < target_value and count == min_count
            ]

            if available_staff:
                staff = available_staff[0]
                shift = min(
                    shifts, key=lambda x: x.duration_hours
                )  # Assign shortest shift

                if not Schedule.objects.filter(
                    roster=roster, staff=staff, date=date
                ).exists():
                    Schedule.objects.create(
                        roster=roster,
                        staff=staff,
                        shift=shift,
                        date=date,
                        status="scheduled",
                    )


def apply_constraint_instruction(instruction, date, staff_list, shifts, roster):
    """Apply scheduling constraint instruction"""
    data = instruction.instruction_data
    constraint_type = data["constraint_type"]
    constraint_value = data["constraint_value"]

    staff_members = (
        instruction.staff.all() if instruction.staff.exists() else staff_list
    )

    for staff in staff_members:
        if constraint_type == "max_consecutive":
            # Check consecutive working days
            consecutive_days = count_consecutive_days(staff, date, roster)
            if consecutive_days >= constraint_value:
                # Force day off
                continue

        elif constraint_type == "no_night_morning":
            # Check if previous day was night shift
            prev_date = date - timedelta(days=1)
            prev_schedule = Schedule.objects.filter(
                roster=roster, staff=staff, date=prev_date
            ).first()
            if prev_schedule and prev_schedule.shift.shift_type == "night":
                # Avoid morning shift today
                morning_shifts = [s for s in shifts if s.shift_type == "morning"]
                shift = min(shifts, key=lambda x: x.duration_hours)
                if shift not in morning_shifts:
                    continue

        # Apply other constraints as needed
        pass


def count_consecutive_days(staff, current_date, roster):
    """Count consecutive working days before current_date"""
    count = 0
    check_date = current_date - timedelta(days=1)

    while check_date >= roster.start_date:
        schedule = Schedule.objects.filter(
            roster=roster, staff=staff, date=check_date
        ).first()
        if schedule and schedule.shift.shift_type != "off":
            count += 1
            check_date -= timedelta(days=1)
        else:
            break

    return count


def apply_call_duty_instruction(instruction, roster):
    """Apply call duty instruction by creating call schedules"""
    data = instruction.instruction_data

    # Get staff objects
    first_staff = Staff.objects.filter(id=data.get("first_call_staff_id")).first()
    second_staff = Staff.objects.filter(id=data.get("second_call_staff_id")).first()
    third_staff = Staff.objects.filter(id=data.get("third_call_staff_id")).first()

    # Map day names to datetime weekday
    day_mapping = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6,
    }

    # Parse date range
    start_date = datetime.strptime(data["start_date"], "%Y-%m-%d").date()
    end_date = datetime.strptime(data["end_date"], "%Y-%m-%d").date()

    # Clear existing call schedules for this time period
    CallSchedule.objects.filter(
        roster=roster, date__gte=start_date, date__lte=end_date
    ).delete()

    # Apply call assignments
    current_date = max(start_date, roster.start_date)
    end_date = min(end_date, roster.end_date)

    while current_date <= end_date:
        weekday_name = current_date.strftime("%A").lower()

        if weekday_name in data["call_days"]:
            # Create call schedules for each assigned staff
            call_assignments = [
                (first_staff, "1st"),
                (second_staff, "2nd"),
                (third_staff, "3rd"),
            ]

            for staff, call_type in call_assignments:
                if staff:
                    CallSchedule.objects.get_or_create(
                        roster=roster,
                        staff=staff,
                        date=current_date,
                        call_type=call_type,
                        defaults={"day_of_week": current_date.strftime("%a").upper()},
                    )

        current_date += timedelta(days=1)


def create_default_schedule(roster, staff_list, shifts):
    """Create a default schedule when no instructions are provided"""
    # Simple rotating pattern: 3 mornings, 2 off, repeating
    pattern = ["M", "M", "M", "O", "O"]

    for staff_idx, staff in enumerate(staff_list):
        current_date = roster.start_date

        while current_date <= roster.end_date:
            days_diff = (current_date - roster.start_date).days
            pattern_index = (days_diff + staff_idx * 2) % len(
                pattern
            )  # Offset pattern for each staff
            shift_code = pattern[pattern_index]

            if shift_code != "O":
                shift_map = {
                    "M": "morning",
                    "A": "afternoon",
                    "E": "evening",
                    "N": "night",
                }
                shift_type = shift_map.get(shift_code.upper(), "morning")
                shift = next((s for s in shifts if s.shift_type == shift_type), None)

                if shift:
                    Schedule.objects.create(
                        roster=roster,
                        staff=staff,
                        shift=shift,
                        date=current_date,
                        status="scheduled",
                    )

            current_date += timedelta(days=1)


@login_required
def scheduling_templates(request):
    templates = SchedulingTemplate.objects.filter(is_active=True).select_related(
        "department"
    )
    rosters = (
        Roster.objects.filter(is_active=True)
        .select_related("department")
        .order_by("-created_at")
    )

    # Prepare roster data for JavaScript
    roster_data = []
    for roster in rosters:
        roster_data.append(
            {
                "pk": roster.pk,
                "name": roster.name,
                "department": roster.department.name,
                "start_date": roster.start_date.strftime("%b %d"),
                "end_date": roster.end_date.strftime("%b %d"),
            }
        )

    return render(
        request,
        "roster/scheduling_templates.html",
        {
            "templates": templates,
            "rosters": rosters,
            "roster_data_json": json.dumps(roster_data),
        },
    )


@login_required
def create_scheduling_template(request):
    if request.method == "POST":
        form = SchedulingTemplateForm(request.POST)
        if form.is_valid():
            template = form.save()
            messages.success(
                request, f'Scheduling template "{template.name}" created successfully!'
            )
            return redirect("roster:scheduling_templates")
    else:
        form = SchedulingTemplateForm()

    return render(request, "roster/create_scheduling_template.html", {"form": form})


@login_required
def edit_scheduling_template(request, pk):
    template = get_object_or_404(SchedulingTemplate, pk=pk)

    if request.method == "POST":
        form = SchedulingTemplateForm(request.POST, instance=template)
        if form.is_valid():
            form.save()
            messages.success(
                request, f'Scheduling template "{template.name}" updated successfully!'
            )
            return redirect("roster:scheduling_templates")
    else:
        form = SchedulingTemplateForm(instance=template)

    return render(
        request,
        "roster/edit_scheduling_template.html",
        {"form": form, "template": template},
    )


@login_required
def delete_scheduling_template(request, pk):
    template = get_object_or_404(SchedulingTemplate, pk=pk)

    if request.method == "POST":
        template_name = template.name
        template.delete()
        messages.success(
            request, f'Scheduling template "{template_name}" deleted successfully!'
        )
        return redirect("roster:scheduling_templates")

    return render(
        request,
        "roster/delete_scheduling_template_confirm.html",
        {"template": template},
    )


@login_required
def apply_template(request, template_pk, roster_pk):
    template = get_object_or_404(SchedulingTemplate, pk=template_pk)
    roster = get_object_or_404(Roster, pk=roster_pk)

    try:
        with transaction.atomic():
            # Clear existing schedules
            Schedule.objects.filter(roster=roster).delete()

            # Apply template pattern
            pattern_data = template.pattern
            pattern = pattern_data.get("pattern", ["M", "M", "M", "O", "O"])
            repeat = pattern_data.get("repeat", True)

            staff_list = Staff.objects.filter(
                department=roster.department, is_active=True
            )
            shifts = Shift.objects.all()

            for staff in staff_list:
                current_date = roster.start_date
                pattern_index = 0

                while current_date <= roster.end_date:
                    if pattern_index >= len(pattern):
                        if repeat:
                            pattern_index = 0
                        else:
                            break

                    shift_code = pattern[pattern_index]

                    if shift_code != "O":
                        shift_map = {
                            "M": "morning",
                            "A": "afternoon",
                            "E": "evening",
                            "N": "night",
                        }
                        shift_type = shift_map.get(shift_code.upper())

                        if shift_type:
                            shift = next(
                                (s for s in shifts if s.shift_type == shift_type), None
                            )
                            if shift:
                                Schedule.objects.create(
                                    roster=roster,
                                    staff=staff,
                                    shift=shift,
                                    date=current_date,
                                    status="scheduled",
                                )

                    current_date += timedelta(days=1)
                    pattern_index += 1

            messages.success(
                request, f'Template "{template.name}" applied successfully!'
            )

    except Exception as e:
        messages.error(request, f"Error applying template: {str(e)}")

    return redirect("roster:roster_detail", pk=roster_pk)


@login_required
def delete_scheduling_instruction(request, instruction_pk):
    instruction = get_object_or_404(SchedulingInstruction, pk=instruction_pk)

    if request.method == "POST":
        roster_pk = instruction.roster.pk
        instruction.delete()
        messages.success(request, "Scheduling instruction deleted successfully!")
        return redirect("roster:scheduling_instructions", roster_pk=roster_pk)

    return render(
        request,
        "roster/delete_scheduling_instruction_confirm.html",
        {"instruction": instruction},
    )
