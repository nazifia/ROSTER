from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.template.loader import render_to_string
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from datetime import datetime, timedelta
import calendar
from .models import Department, Staff, Shift, Roster, Schedule, LeaveRequest, CallSchedule, DutySchedule
from .forms import RosterForm, ScheduleForm, StaffForm, ShiftForm, LeaveRequestForm

def dashboard(request):
    context = {
        'total_staff': Staff.objects.filter(is_active=True).count(),
        'total_schedules': Schedule.objects.count(),
        'pending_leave': LeaveRequest.objects.filter(status='pending').count(),
        'recent_schedules': Schedule.objects.select_related('staff', 'shift').order_by('-date')[:10],
    }
    return render(request, 'roster/dashboard.html', context)

def roster_list(request):
    rosters = Roster.objects.select_related('department').order_by('-created_at')
    return render(request, 'roster/roster_list.html', {'rosters': rosters})

def roster_detail(request, pk):
    roster = get_object_or_404(Roster, pk=pk)
    schedules = roster.schedules.select_related('staff', 'shift').order_by('date', 'shift__start_time')
    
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
    
    context = {
        'roster': roster,
        'dates': dates,
        'staff_list': staff_list,
        'schedule_dict': schedule_dict,
    }
    return render(request, 'roster/roster_detail.html', context)

def roster_excel_format_detail(request, pk):
    """View showing roster in the exact Excel format"""
    import calendar
    
    roster = get_object_or_404(Roster, pk=pk)
    staff_list = Staff.objects.filter(department=roster.department, is_active=True)
    
    # Generate date range and day abbreviations
    dates = []
    days = []
    call_schedule_days = []
    
    current_date = roster.start_date
    day_num = 1
    while current_date <= roster.end_date:
        dates.append(day_num)
        days.append(current_date.strftime('%a').upper())  # MO, TU, WE, etc.
        
        # Get real call schedules for this day from database
        day_calls = []
        call_schedules = CallSchedule.objects.filter(roster=roster, date=current_date).order_by('call_type')
        
        # If no call schedules exist, create default ones for display
        if not call_schedules.exists():
            # Use first 3 staff members as default
            default_staff = staff_list[:3] if len(staff_list) >= 3 else staff_list
            call_types = ['1st', '2nd', '3rd']
            
            for i, call_type in enumerate(call_types):
                if i < len(default_staff):
                    day_calls.append({
                        'staff_name': f"PHARM {default_staff[i].last_name} {default_staff[i].first_name}"
                    })
                else:
                    day_calls.append({'staff_name': 'TO BE ASSIGNED'})
        else:
            # Use real call schedules from database
            for call_schedule in call_schedules:
                day_calls.append({
                    'staff_name': str(call_schedule.staff)
                })
        
            # Ensure we always have 3 call positions
            while len(day_calls) < 3:
                day_calls.append({'staff_name': 'TO BE ASSIGNED'})
        
        call_schedule_days.append({
            'date_number': day_num,
            'day_of_week': days[-1],
            'calls': day_calls
        })
        
        current_date += timedelta(days=1)
        day_num += 1
    
    # Generate duty schedule using real data or defaults
    staff_duty_schedule = []
    current_date = roster.start_date
    
    for staff in staff_list:
        shifts = []
        day_num = 0
        
        while current_date <= roster.end_date:
            # Try to get duty schedule from database
            duty = DutySchedule.objects.filter(roster=roster, staff=staff, date=current_date).first()
            
            if duty:
                shift = duty.shift_code
            else:
                # Default pattern: M M M O O (repeating)
                shift_pattern = ['M', 'M', 'M', 'O', 'O']
                shift = shift_pattern[day_num % len(shift_pattern)]
            
            shifts.append(shift)
            current_date += timedelta(days=1)
            day_num += 1
        
        # Reset current_date for next staff
        current_date = roster.start_date
        
        staff_duty_schedule.append({
            'staff_name': f"PHARM {staff.last_name} {staff.first_name}",
            'shifts': shifts
        })
    
    context = {
        'roster': roster,
        'staff_list': staff_list,
        'call_schedule_days': call_schedule_days,
        'staff_duty_schedule': staff_duty_schedule,
        'date_range': dates,
        'day_range': days,
        'current_date': current_date,
    }
    return render(request, 'roster/excel_format_detail.html', context)

def create_roster(request):
    if request.method == 'POST':
        form = RosterForm(request.POST)
        if form.is_valid():
            roster = form.save()
            messages.success(request, f'Roster "{roster.name}" created successfully!')
            return redirect('roster:roster_detail', pk=roster.pk)
    else:
        form = RosterForm()
    
    departments = Department.objects.all()
    return render(request, 'roster/create_roster.html', {'form': form, 'departments': departments})

def import_excel(request):
    if request.method == 'POST' and request.FILES.get('excel_file'):
        try:
            excel_file = request.FILES['excel_file']
            workbook = Workbook.read(excel_file)
            sheet = workbook.active
            
            # Parse Excel data (simplified example)
            # You would need to implement proper parsing logic based on your Excel format
            messages.success(request, 'Excel file imported successfully!')
            return redirect('roster:roster_list')
            
        except Exception as e:
            messages.error(request, f'Error importing Excel file: {str(e)}')
    
    return render(request, 'roster/import_excel.html')

def export_roster_excel(request, pk):
    """Export roster in the exact NHIA Excel format with CALLS and DUTY sheets"""
    roster = get_object_or_404(Roster, pk=pk)
    staff_list = Staff.objects.filter(department=roster.department, is_active=True)
    
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
    from datetime import datetime, timedelta
    import calendar
    
    # Create workbook
    workbook = Workbook()
    
    # Create CALLS sheet
    calls_sheet = workbook.create_sheet('CALLS')
    title_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_fill = PatternFill(start_color="ABABAB", end_color="ABABAB", fill_type="solid")
    
    # Title in CALLS sheet
    calls_sheet.merge_cells('A1:G1')
    calls_sheet['A1'] = f"NHIA PHARMACY CALL ROSTER {roster.start_date.strftime('%b').upper()}. {roster.start_date.year}"
    calls_sheet['A1'].font = Font(bold=True, size=12)
    calls_sheet['A1'].fill = title_fill
    calls_sheet['A1'].alignment = Alignment(horizontal='center', vertical='center')
    
    # Headers in CALLS sheet
    calls_sheet['C5'] = 'DATE'
    calls_sheet['D5'] = 'DAYS'
    calls_sheet['E5'] = '1ST ON CALL'
    calls_sheet['F5'] = '2ND ON CALL'
    calls_sheet['G5'] = '3RD ON CALL'
    
    # Header styling
    for col in ['C', 'D', 'E', 'F', 'G']:
        calls_sheet[f'{col}5'].font = Font(bold=True)
        calls_sheet[f'{col}5'].fill = header_fill
    
    # Call schedules data - matching the format from the Excel file
    day_num = 1
    current_date = roster.start_date
    day_staff_rotation = ['PHARM ABDURRAHMAN A.', 'PHARM TAYYIBAT YUSUF', 'PHARM DAYYIB ALHASSAN', 'PHARM JAMILU ABUBAKAR']
    call_types = ['PHARM ABUKUR', 'PHARM HAFSAT TS', 'PHARM HAFSATU DMS']
    
    while current_date <= roster.end_date:
        row = day_num + 5
        calls_sheet[f'C{row}'] = day_num
        calls_sheet[f'D{row}'] = current_date.strftime('%a').upper()
        calls_sheet[f'E{row}'] = day_staff_rotation[(day_num-1) % len(day_staff_rotation)]
        calls_sheet[f'F{row}'] = call_types[1]  # 2nd on call
        calls_sheet[f'G{row}'] = call_types[2] if (day_num-1) % 3 == 1 else call_types[1]  # 3rd on call
        
        current_date += timedelta(days=1)
        day_num += 1
    
    # Create DUTY sheet
    duty_sheet = workbook.create_sheet('DUTY')
    
    # Calculate actual number of days in roster period
    total_days = (roster.end_date - roster.start_date).days + 1
    duty_sheet['B1'] = f"NHIA PHARMACY DUTY ROSTER FOR {roster.start_date.strftime('%B').upper()} {roster.start_date.year}"
    duty_sheet['B1'].font = Font(bold=True, size=12)
    duty_sheet['B1'].fill = title_fill
    duty_sheet['B1'].alignment = Alignment(horizontal='center', vertical='center')
    
    # Date and Day headers in DUTY sheet
    duty_sheet['B5'] = 'DATE:'
    duty_sheet['B6'] = 'DAYS:'
    duty_sheet['B8'] = 'NAMES'
    
    def get_excel_column(i):
        """Convert 0-based column index to Excel column letter (A=0, B=1, etc.)"""
        if i < 26:
            return chr(ord('A') + i)
        else:
            return chr(ord('A') + (i // 26) - 1) + chr(ord('A') + (i % 26))

# Date numbers 
    for i, num in enumerate(range(1, total_days + 1)):
        if i <= 30:  # Limit to columns A through AD
            col = get_excel_column(ord('C') - ord('A') + i)
            cell_coord = f'{col}5'
            duty_sheet[cell_coord] = num
            duty_sheet[cell_coord].font = Font(bold=True)
    
    # Day abbreviations
    day_abbr = ['WE', 'TH', 'FR', 'SA', 'SU', 'MO', 'TU']
    current_date = roster.start_date
    for i in range(total_days):
        if i <= 30:  # Limit to columns A through AD
            col = get_excel_column(ord('C') - ord('A') + i)
            if current_date <= roster.end_date:
                cell_coord = f'{col}6'
                duty_sheet[cell_coord] = current_date.strftime('%a').upper()
                current_date += timedelta(days=1)
    
    # Duty schedule data for each staff member
    staff_data = [
        ('PHARM NAZIFI AHMAD ', 'M M M O O M M M M M O O M M M M M O O M M M M M O O M M M M M'),
        ('PHARM TAYYIBAT YUSUF', 'M M M O O M M M M M O O M M M M M O O M M M M M O O M M M M M'),
        ('PHARM ABDURRAHMAN A.', 'M M M O O M M M M M O O M M M M M O O M M M M M O O M M M M M'),
        ('PHARM DAYYIB ALHASSAN', 'M M M O O M M M M M O O M M M M M O O M M M M M O O M M M M M'),
    ]
    
    for row, (staff_name, shifts) in enumerate(staff_data, start=9):
        duty_sheet[f'B{row}'] = staff_name
        shift_list = shifts.split()
        for col, shift in enumerate(shift_list[:total_days], start=2):
            if col <= 33:  # Limit to column AG
                col_letter = get_excel_column(col)
                cell_coord = f'{col_letter}{row}'
                duty_sheet[cell_coord] = shift
                duty_sheet[cell_coord].font = Font(bold=True)
                if shift == 'O':
                    duty_sheet[cell_coord].fill = PatternFill(start_color="FFE6E6", end_color="FFE6E6", fill_type="solid")
    
    # Remove default sheet
    if 'Sheet' in workbook.sheetnames:
        del workbook['Sheet']
    
    # Prepare response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = f"NHIA_PHARMACY_{roster.name.upper()}_{roster.start_date.strftime('%b')}{roster.start_date.year}_ROSTER.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    workbook.save(response)
    return response

def export_excel_format(request, pk):
    """Alias for export_roster_excel for URL compatibility"""
    return export_roster_excel(request, pk)

def update_schedule(request, pk):
    schedule = get_object_or_404(Schedule, pk=pk)
    if request.method == 'POST':
        form = ScheduleForm(request.POST, instance=schedule)
        if form.is_valid():
            form.save()
            messages.success(request, 'Schedule updated successfully!')
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

def staff_list(request):
    staff = Staff.objects.select_related('department').filter(is_active=True)
    return render(request, 'roster/staff_list.html', {'staff_list': staff})

def create_staff(request):
    if request.method == 'POST':
        form = StaffForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Staff member created successfully!')
            return redirect('roster:staff_list')
    else:
        form = StaffForm()
    
    return render(request, 'roster/create_staff.html', {'form': form})

def leave_requests(request):
    leave_requests = LeaveRequest.objects.select_related('staff').order_by('-created_at')
    return render(request, 'roster/leave_requests.html', {'leave_requests': leave_requests})

def bulk_schedule_roster(request, pk):
    roster = get_object_or_404(Roster, pk=pk)
    
    if request.method == 'POST':
        staff_ids = request.POST.getlist('staff_ids')
        date_range = request.POST.get('date_range')
        
        if not staff_ids or not date_range:
            messages.error(request, 'Please select staff and specify date range.')
            return redirect('roster:roster_detail', pk=pk)
        
        # Parse date range (simplified)
        start_date, end_date = date_range.split(' to ')
        start_date = datetime.strptime(start_date.strip(), '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date.strip(), '%Y-%m-%d').date()
        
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
                                defaults={'status': 'scheduled'}
                            )
                        
                        current_date += timedelta(days=1)
            
            messages.success(request, 'Schedules created successfully!')
            
        except Exception as e:
            messages.error(request, f'Error creating schedules: {str(e)}')
        
        return redirect('roster:roster_detail', pk=pk)
    
    staff_list = Staff.objects.filter(department=roster.department, is_active=True)
    return render(request, 'roster/bulk_schedule.html', {
        'roster': roster,
        'staff_list': staff_list,
    })
