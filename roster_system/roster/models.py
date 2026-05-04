from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.utils import timezone


class CustomUserManager(BaseUserManager):
    def create_user(self, mobile_number, password=None, **extra_fields):
        if not mobile_number:
            raise ValueError("Mobile number is required")
        user = self.model(mobile_number=mobile_number, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, mobile_number, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(mobile_number, password, **extra_fields)


class CustomUser(AbstractBaseUser, PermissionsMixin):
    mobile_number = models.CharField(max_length=15, unique=True)
    email = models.EmailField(blank=True, null=True)
    first_name = models.CharField(max_length=50, blank=True)
    last_name = models.CharField(max_length=50, blank=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = CustomUserManager()

    USERNAME_FIELD = "mobile_number"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    def __str__(self):
        return f"{self.mobile_number} - {self.get_full_name()}"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self):
        return self.first_name

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"


class Department(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Staff(models.Model):
    ROLE_CHOICES = [
        ("pharmacist", "Pharmacist"),
        ("technician", "Technician"),
        ("assistant", "Assistant"),
        ("intern", "Intern"),
    ]

    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField(blank=True, null=True, unique=True)
    phone = models.CharField(max_length=20, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True)
    max_hours_per_week = models.IntegerField(default=40)
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="staff_profile",
    )

    def __str__(self):
        return f"PHARM {self.last_name} {self.first_name}"

    class Meta:
        ordering = ["last_name", "first_name"]


class Shift(models.Model):
    SHIFT_TYPE_CHOICES = [
        ("morning", "Morning (M)"),
        ("afternoon", "Afternoon (A)"),
        ("evening", "Evening (E)"),
        ("night", "Night (N)"),
        ("off", "Off (O)"),
    ]

    name = models.CharField(max_length=50)
    shift_type = models.CharField(max_length=20, choices=SHIFT_TYPE_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    duration_hours = models.IntegerField(help_text="Duration in hours")

    def __str__(self):
        return f"{self.name} ({self.shift_type})"


class Roster(models.Model):
    name = models.CharField(max_length=100)
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"NHIA PHARMACY {self.name.upper()} {self.start_date.strftime('%b')}. {self.start_date.year}"

    class Meta:
        ordering = ["-created_at"]


class CallSchedule(models.Model):
    """Model for tracking call schedules - matches CALLS sheet format"""

    CALL_TYPE_CHOICES = [
        ("1st", "1ST ON CALL"),
        ("2nd", "2ND ON CALL"),
        ("3rd", "3RD ON CALL"),
    ]

    roster = models.ForeignKey(
        Roster, on_delete=models.CASCADE, related_name="call_schedules"
    )
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    date = models.DateField()
    day_of_week = models.CharField(max_length=3)  # WE, TH, FR, SA, SU, MO, TU
    call_type = models.CharField(max_length=5, choices=CALL_TYPE_CHOICES)

    class Meta:
        unique_together = ["staff", "date", "call_type"]
        ordering = ["date", "call_type"]

    def __str__(self):
        return f"{self.staff} - {self.call_type} on {self.day_of_week} {self.date}"


class DutySchedule(models.Model):
    """Model for tracking duty schedules - matches DUTY sheet format"""

    roster = models.ForeignKey(
        Roster, on_delete=models.CASCADE, related_name="duty_schedules"
    )
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    date = models.DateField()
    day_of_week = models.CharField(max_length=3)  # WE, TH, FR, SA, SU, MO, TU
    shift_code = models.CharField(max_length=1)  # M, O

    class Meta:
        unique_together = ["staff", "date"]
        ordering = ["date"]

    def __str__(self):
        return f"{self.staff} - {self.shift_code} on {self.day_of_week} {self.date}"


class Schedule(models.Model):
    STATUS_CHOICES = [
        ("scheduled", "Scheduled"),
        ("confirmed", "Confirmed"),
        ("completed", "Completed"),
        ("absent", "Absent"),
        ("leave", "Leave"),
    ]

    roster = models.ForeignKey(
        Roster, on_delete=models.CASCADE, related_name="schedules"
    )
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE)
    date = models.DateField()
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="scheduled"
    )
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = ["staff", "date", "shift"]
        ordering = ["date", "shift__start_time"]

    def __str__(self):
        return f"{self.staff} - {self.shift} on {self.date}"


class LeaveRequest(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]

    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(
        CustomUser, on_delete=models.SET_NULL, null=True, blank=True
    )

    def __str__(self):
        return f"{self.staff} - {self.start_date} to {self.end_date}"

    @property
    def duration_days(self):
        """Calculate the duration of the leave request in days"""
        return (
            self.end_date - self.start_date
        ).days + 1  # Include both start and end dates

    def get_status_display(self):
        """Get human readable status"""
        return dict(self.STATUS_CHOICES).get(self.status, self.status.title())


class SchedulingTemplate(models.Model):
    """Predefined scheduling patterns that users can apply"""

    name = models.CharField(max_length=100)
    description = models.TextField()
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    pattern = models.JSONField(
        help_text="JSON structure defining the scheduling pattern"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.department.name}"


class SchedulingInstruction(models.Model):
    """User-provided instructions for how to schedule staff"""

    PRIORITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("critical", "Critical"),
    ]

    INSTRUCTION_TYPE_CHOICES = [
        ("availability", "Staff Availability"),
        ("preference", "Shift Preference"),
        ("constraint", "Scheduling Constraint"),
        ("balance", "Workload Balance"),
        ("pattern", "Repeating Pattern"),
        ("call_duty", "Call Duty Assignment"),
        ("custom", "Custom Rule"),
    ]

    roster = models.ForeignKey(
        Roster, on_delete=models.CASCADE, related_name="scheduling_instructions"
    )
    instruction_type = models.CharField(max_length=20, choices=INSTRUCTION_TYPE_CHOICES)
    title = models.CharField(max_length=200)
    description = models.TextField()
    staff = models.ManyToManyField(
        Staff, blank=True, help_text="Staff members this instruction applies to"
    )
    priority = models.CharField(
        max_length=10, choices=PRIORITY_CHOICES, default="medium"
    )
    instruction_data = models.JSONField(
        help_text="JSON data containing instruction details"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        CustomUser, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        ordering = ["-priority", "created_at"]

    def __str__(self):
        return f"{self.title} - {self.roster.name}"


class SchedulingRule(models.Model):
    """Automated rules generated from user instructions"""

    RULE_TYPE_CHOICES = [
        ("max_hours", "Maximum Hours per Week"),
        ("min_rest", "Minimum Rest Between Shifts"),
        ("consecutive_days", "Maximum Consecutive Days"),
        ("weekend_balance", "Weekend Work Balance"),
        ("skill_mix", "Skill Level Mixing"),
        ("pattern_match", "Pattern Matching"),
    ]

    instruction = models.ForeignKey(
        SchedulingInstruction, on_delete=models.CASCADE, related_name="rules"
    )
    rule_type = models.CharField(max_length=20, choices=RULE_TYPE_CHOICES)
    parameters = models.JSONField(help_text="Parameters for the rule")
    weight = models.IntegerField(
        default=1, help_text="Importance weight for optimization"
    )

    def __str__(self):
        return f"{self.get_rule_type_display()} - {self.instruction.title}"
