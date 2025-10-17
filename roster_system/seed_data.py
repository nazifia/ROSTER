#!/usr/bin/env python
import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'roster_system.settings')
django.setup()

from roster.models import Department, Staff, Shift, Roster, Schedule
from django.utils import timezone
from datetime import timedelta

def create_seed_data():
    print("Creating seed data...")
    
    # Create departments
    pharmacy_dept, _ = Department.objects.get_or_create(
        name="Pharmacy",
        defaults={'description': 'Main pharmacy department'}
    )
    
    # Create shifts
    shifts = [
        {'name': 'Morning Shift', 'shift_type': 'morning', 'start_time': '08:00', 'end_time': '16:00', 'duration_hours': 8},
        {'name': 'Afternoon Shift', 'shift_type': 'afternoon', 'start_time': '16:00', 'end_time': '00:00', 'duration_hours': 8},
        {'name': 'Night Shift', 'shift_type': 'night', 'start_time': '00:00', 'end_time': '08:00', 'duration_hours': 8},
    ]
    
    created_shifts = []
    for shift_data in shifts:
        shift, created = Shift.objects.get_or_create(
            name=shift_data['name'],
            defaults=shift_data
        )
        created_shifts.append(shift)
        print(f"Created shift: {shift.name}")
    
    # Create staff
    staff_data = [
        {'first_name': 'John', 'last_name': 'Smith', 'email': 'john.smith@hospital.com', 'role': 'pharmacist', 'department': pharmacy_dept},
        {'first_name': 'Jane', 'last_name': 'Doe', 'email': 'jane.doe@hospital.com', 'role': 'technician', 'department': pharmacy_dept},
        {'first_name': 'Michael', 'last_name': 'Johnson', 'email': 'michael.johnson@hospital.com', 'role': 'assistant', 'department': pharmacy_dept},
        {'first_name': 'Sarah', 'last_name': 'Williams', 'email': 'sarah.williams@hospital.com', 'role': 'pharmacist', 'department': pharmacy_dept},
        {'first_name': 'David', 'last_name': 'Brown', 'email': 'david.brown@hospital.com', 'role': 'intern', 'department': pharmacy_dept},
    ]
    
    created_staff = []
    for staff_info in staff_data:
        staff, created = Staff.objects.get_or_create(
            email=staff_info['email'],
            defaults=staff_info
        )
        created_staff.append(staff)
        print(f"Created staff: {staff.first_name} {staff.last_name}")
    
    # Create a sample roster
    today = timezone.now().date()
    start_date = today
    end_date = today + timedelta(days=30)
    
    roster, created = Roster.objects.get_or_create(
        name="October 2025 Pharmacy Roster",
        defaults={
            'department': pharmacy_dept,
            'start_date': start_date,
            'end_date': end_date,
            'is_active': True
        }
    )
    print(f"Created roster: {roster.name}")
    
    # Create some sample schedules
    import random
    days_created = 0
    current_date = start_date
    
    while current_date <= end_date and days_created < 7:  # Limited to 7 days for demo
        for staff in created_staff[:3]:  # Limit to first 3 staff members
            if random.choice([True, False]) and days_created < 7:
                shift = random.choice(created_shifts)
                schedule, created = Schedule.objects.get_or_create(
                    roster=roster,
                    staff=staff,
                    date=current_date,
                    shift=shift,
                    defaults={'status': 'scheduled'}
                )
                if created:
                    print(f"Created schedule: {staff.first_name} - {shift.name} on {current_date}")
        
        current_date += timedelta(days=1)
        days_created += 1
    
    print("\nSeed data creation completed!")
    print(f"Departments: {Department.objects.count()}")
    print(f"Staff: {Staff.objects.count()}")
    print(f"Shifts: {Shift.objects.count()}")
    print(f"Rosters: {Roster.objects.count()}")
    print(f"Schedules: {Schedule.objects.count()}")

if __name__ == '__main__':
    create_seed_data()
