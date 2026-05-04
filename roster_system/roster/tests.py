from django.test import TestCase, Client
from django.urls import reverse
from datetime import date, timedelta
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
)


class CustomUserModelTest(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            mobile_number="080123456789",
            password="testpass123",
            first_name="Test",
            last_name="User",
        )

    def test_user_creation(self):
        self.assertEqual(self.user.mobile_number, "080123456789")
        self.assertEqual(self.user.first_name, "Test")
        self.assertEqual(str(self.user), "080123456789 - Test User")

    def test_get_full_name(self):
        self.assertEqual(self.user.get_full_name(), "Test User")

    def test_mobile_number_unique(self):
        with self.assertRaises(Exception):
            CustomUser.objects.create_user(
                mobile_number="080123456789", password="anotherpass"
            )


class DepartmentModelTest(TestCase):
    def setUp(self):
        self.department = Department.objects.create(
            name="Pharmacy", description="Main pharmacy department"
        )

    def test_department_creation(self):
        self.assertEqual(self.department.name, "Pharmacy")
        self.assertEqual(str(self.department), "Pharmacy")

    def test_department_count(self):
        self.assertEqual(Department.objects.count(), 1)


class StaffModelTest(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Pharmacy")
        self.staff = Staff.objects.create(
            first_name="John",
            last_name="Doe",
            email="john.doe@hospital.com",
            role="pharmacist",
            department=self.department,
        )

    def test_staff_creation(self):
        self.assertEqual(self.staff.first_name, "John")
        self.assertEqual(self.staff.last_name, "Doe")
        self.assertEqual(str(self.staff), "PHARM Doe John")

    def test_staff_unique_email(self):
        with self.assertRaises(Exception):
            Staff.objects.create(
                first_name="Jane",
                last_name="Doe",
                email="john.doe@hospital.com",
                role="technician",
                department=self.department,
            )


class ShiftModelTest(TestCase):
    def setUp(self):
        self.shift = Shift.objects.create(
            name="Morning Shift",
            shift_type="morning",
            start_time="08:00",
            end_time="16:00",
            duration_hours=8,
        )

    def test_shift_creation(self):
        self.assertEqual(self.shift.name, "Morning Shift")
        self.assertEqual(self.shift.shift_type, "morning")
        self.assertEqual(str(self.shift), "Morning Shift (morning)")


class RosterModelTest(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Pharmacy")
        self.roster = Roster.objects.create(
            name="October 2025",
            department=self.department,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=30),
            is_active=True,
        )

    def test_roster_creation(self):
        self.assertEqual(self.roster.name, "October 2025")
        self.assertTrue(self.roster.is_active)


class ScheduleModelTest(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Pharmacy")
        self.staff = Staff.objects.create(
            first_name="John",
            last_name="Doe",
            role="pharmacist",
            department=self.department,
        )
        self.shift = Shift.objects.create(
            name="Morning",
            shift_type="morning",
            start_time="08:00",
            end_time="16:00",
            duration_hours=8,
        )
        self.roster = Roster.objects.create(
            name="Test Roster",
            department=self.department,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=7),
        )
        self.schedule = Schedule.objects.create(
            roster=self.roster,
            staff=self.staff,
            shift=self.shift,
            date=date.today(),
            status="scheduled",
        )

    def test_schedule_creation(self):
        self.assertEqual(self.schedule.status, "scheduled")
        self.assertEqual(
            str(self.schedule), f"{self.staff} - {self.shift} on {date.today()}"
        )


class LeaveRequestModelTest(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Pharmacy")
        self.staff = Staff.objects.create(
            first_name="John",
            last_name="Doe",
            role="pharmacist",
            department=self.department,
        )
        self.leave = LeaveRequest.objects.create(
            staff=self.staff,
            start_date=date.today() + timedelta(days=1),
            end_date=date.today() + timedelta(days=3),
            reason="Personal leave",
            status="pending",
        )

    def test_leave_request_creation(self):
        self.assertEqual(self.leave.status, "pending")
        self.assertEqual(self.leave.reason, "Personal leave")

    def test_duration_days_property(self):
        self.assertEqual(self.leave.duration_days, 3)


class AuthViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = CustomUser.objects.create_user(
            mobile_number="080123456789",
            password="testpass123",
            first_name="Test",
            last_name="User",
        )
        self.department = Department.objects.create(name="Pharmacy")
        self.staff = Staff.objects.create(
            first_name="John",
            last_name="Doe",
            role="pharmacist",
            department=self.department,
        )
        self.shift = Shift.objects.create(
            name="Morning",
            shift_type="morning",
            start_time="08:00",
            end_time="16:00",
            duration_hours=8,
        )
        self.roster = Roster.objects.create(
            name="Test Roster",
            department=self.department,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=7),
        )

    def test_login_required_dashboard(self):
        response = self.client.get(reverse("roster:dashboard"))
        self.assertNotEqual(response.status_code, 200)

    def test_login_view_get(self):
        response = self.client.get(reverse("roster:login"))
        self.assertEqual(response.status_code, 200)

    def test_login_view_post_success(self):
        response = self.client.post(
            reverse("roster:login"),
            {"mobile_number": "080123456789", "password": "testpass123"},
            follow=True,
        )
        self.assertTrue(response.context["user"].is_authenticated)

    def test_login_view_post_invalid(self):
        response = self.client.post(
            reverse("roster:login"),
            {"mobile_number": "080123456789", "password": "wrongpassword"},
        )
        self.assertFalse(response.context["user"].is_authenticated)

    def test_dashboard_view(self):
        self.client.login(username="080123456789", password="testpass123")
        response = self.client.get(reverse("roster:dashboard"))
        self.assertEqual(response.status_code, 200)

    def test_roster_list_view(self):
        self.client.login(username="080123456789", password="testpass123")
        response = self.client.get(reverse("roster:roster_list"))
        self.assertEqual(response.status_code, 200)

    def test_roster_detail_view(self):
        self.client.login(username="080123456789", password="testpass123")
        response = self.client.get(
            reverse("roster:roster_detail", kwargs={"pk": self.roster.pk})
        )
        self.assertEqual(response.status_code, 200)

    def test_staff_list_view(self):
        self.client.login(username="080123456789", password="testpass123")
        response = self.client.get(reverse("roster:staff_list"))
        self.assertEqual(response.status_code, 200)

    def test_leave_requests_view(self):
        self.client.login(username="080123456789", password="testpass123")
        response = self.client.get(reverse("roster:leave_requests"))
        self.assertEqual(response.status_code, 200)

    def test_logout_view(self):
        self.client.login(username="080123456789", password="testpass123")
        response = self.client.get(reverse("roster:logout"), follow=True)
        self.assertFalse(response.context["user"].is_authenticated)


class CallScheduleModelTest(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Pharmacy")
        self.staff = Staff.objects.create(
            first_name="John",
            last_name="Doe",
            role="pharmacist",
            department=self.department,
        )
        self.roster = Roster.objects.create(
            name="Test Roster",
            department=self.department,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=7),
        )
        self.call = CallSchedule.objects.create(
            roster=self.roster,
            staff=self.staff,
            date=date.today(),
            day_of_week="MO",
            call_type="1st",
        )

    def test_call_schedule_creation(self):
        self.assertEqual(self.call.call_type, "1st")
        self.assertEqual(self.call.day_of_week, "MO")


class DutyScheduleModelTest(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Pharmacy")
        self.staff = Staff.objects.create(
            first_name="John",
            last_name="Doe",
            role="pharmacist",
            department=self.department,
        )
        self.roster = Roster.objects.create(
            name="Test Roster",
            department=self.department,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=7),
        )
        self.duty = DutySchedule.objects.create(
            roster=self.roster,
            staff=self.staff,
            date=date.today(),
            day_of_week="MO",
            shift_code="M",
        )

    def test_duty_schedule_creation(self):
        self.assertEqual(self.duty.shift_code, "M")
        self.assertEqual(self.duty.day_of_week, "MO")
