from django import forms
from .models import Department, Staff, Shift, Roster, Schedule, LeaveRequest, SchedulingTemplate, SchedulingInstruction
import json

class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['name', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

class StaffForm(forms.ModelForm):
    email = forms.CharField(required=False, help_text="Optional - Leave blank if no email is available")
    
    class Meta:
        model = Staff
        fields = ['first_name', 'last_name', 'email', 'phone', 'role', 'department', 'is_active', 'max_hours_per_week']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'max_hours_per_week': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 60}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and email.strip():
            # Validate email format if provided
            from django.core.validators import validate_email
            from django.core.exceptions import ValidationError
            try:
                validate_email(email)
            except ValidationError:
                raise forms.ValidationError('Please enter a valid email address.')
        # Return None for empty email to handle unique constraint properly
        return email.strip() if email and email.strip() else None

class ShiftForm(forms.ModelForm):
    class Meta:
        model = Shift
        fields = ['name', 'shift_type', 'start_time', 'end_time', 'duration_hours']
        widgets = {
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
            'duration_hours': forms.NumberInput(attrs={'min': 1, 'max': 24}),
        }

class RosterForm(forms.ModelForm):
    class Meta:
        model = Roster
        fields = ['name', 'department', 'start_date', 'end_date', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class ScheduleForm(forms.ModelForm):
    class Meta:
        model = Schedule
        fields = ['staff', 'shift', 'date', 'status', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }

class LeaveRequestForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ['staff', 'start_date', 'end_date', 'reason']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'reason': forms.Textarea(attrs={'rows': 3}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        staff = cleaned_data.get('staff')
        
        if start_date and end_date:
            # Validate date range
            if start_date > end_date:
                raise forms.ValidationError("End date must be after start date")
            
            # Check that start date is not in the past
            from django.utils import timezone
            today = timezone.now().date()
            if start_date < today:
                raise forms.ValidationError("Leave start date cannot be in the past")
            
            # Check for overlapping leave requests
            if staff:
                overlapping = LeaveRequest.objects.filter(
                    staff=staff,
                    status__in=['pending', 'approved'],
                    start_date__lte=end_date,
                    end_date__gte=start_date
                ).exists()
                
                if overlapping:
                    raise forms.ValidationError(
                        "This staff member already has an existing leave request during this period"
                    )
        
        return cleaned_data

class ScheduleFilterForm(forms.Form):
    staff = forms.ModelChoiceField(queryset=Staff.objects.filter(is_active=True), required=False)
    shift = forms.ModelChoiceField(queryset=Shift.objects.all(), required=False)
    status = forms.ChoiceField(choices=[('', 'All')] + Schedule.STATUS_CHOICES, required=False)
    start_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), required=False)
    end_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), required=False)

class BulkScheduleForm(forms.Form):
    staff_ids = forms.ModelMultipleChoiceField(
        queryset=Staff.objects.filter(is_active=True),
        widget=forms.CheckboxSelectMultiple
    )
    start_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    end_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    shift = forms.ModelChoiceField(queryset=Shift.objects.all())
    status = forms.ChoiceField(choices=Schedule.STATUS_CHOICES, initial='scheduled')

class SchedulingTemplateForm(forms.ModelForm):
    name = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    description = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control'})
    )
    pattern = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 6, 
            'class': 'form-control',
            'placeholder': '{"pattern": ["M", "M", "M", "O", "O"], "repeat": true}'
        })
    )
    is_active = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        required=False
    )
    
    class Meta:
        model = SchedulingTemplate
        fields = ['name', 'description', 'department', 'pattern', 'is_active']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.pattern:
            # Convert the JSON pattern to a formatted string for display
            import json
            pattern_str = json.dumps(self.instance.pattern, indent=2, ensure_ascii=False)
            self.fields['pattern'].initial = pattern_str
    
    def clean_pattern(self):
        pattern = self.cleaned_data.get('pattern')
        try:
            json.loads(pattern)
            return pattern
        except json.JSONDecodeError:
            raise forms.ValidationError('Invalid JSON format in pattern field.')

class SchedulingInstructionForm(forms.ModelForm):
    class Meta:
        model = SchedulingInstruction
        fields = ['instruction_type', 'title', 'description', 'staff', 'priority', 'instruction_data', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'staff': forms.SelectMultiple(attrs={'class': 'form-select'}),
            'instruction_data': forms.Textarea(attrs={'rows': 4, 'class': 'form-control', 'placeholder': '{"days": ["weekend"], "shift_type": "morning"}'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def clean_instruction_data(self):
        instruction_data = self.cleaned_data.get('instruction_data')
        try:
            json.loads(instruction_data)
            return instruction_data
        except json.JSONDecodeError:
            raise forms.ValidationError('Invalid JSON format in instruction data field.')

class AvailabilityInstructionForm(forms.Form):
    """Form for availability-based instructions"""
    title = forms.CharField(max_length=200)
    staff = forms.ModelMultipleChoiceField(
        queryset=Staff.objects.filter(is_active=True),
        widget=forms.SelectMultiple(attrs={
            'class': 'form-select', 
            'size': '6',
            'data-live-search': 'true'
        })
    )
    priority = forms.ChoiceField(
        choices=SchedulingInstruction.PRIORITY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    available_days = forms.MultipleChoiceField(
        choices=[
            ('monday', 'Monday'),
            ('tuesday', 'Tuesday'),
            ('wednesday', 'Wednesday'),
            ('thursday', 'Thursday'),
            ('friday', 'Friday'),
            ('saturday', 'Saturday'),
            ('sunday', 'Sunday'),
        ],
        widget=forms.CheckboxSelectMultiple
    )
    preferred_shifts = forms.ModelMultipleChoiceField(
        queryset=Shift.objects.all(), 
        widget=forms.CheckboxSelectMultiple
    )
    unavailable_dates = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': '2024-01-01, 2024-01-15 (comma-separated dates)'}),
        required=False
    )

class CallDutyInstructionForm(forms.Form):
    """Form for call duty assignment instructions"""
    title = forms.CharField(max_length=200)
    priority = forms.ChoiceField(
        choices=SchedulingInstruction.PRIORITY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    # Call type assignments
    first_call_staff = forms.ModelChoiceField(
        queryset=Staff.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="1st On Call Staff",
        required=False
    )
    second_call_staff = forms.ModelChoiceField(
        queryset=Staff.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="2nd On Call Staff",
        required=False
    )
    third_call_staff = forms.ModelChoiceField(
        queryset=Staff.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="3rd On Call Staff",
        required=False
    )
    
    # Days this assignment applies to
    call_days = forms.MultipleChoiceField(
        choices=[
            ('monday', 'Monday'),
            ('tuesday', 'Tuesday'),
            ('wednesday', 'Wednesday'),
            ('thursday', 'Thursday'),
            ('friday', 'Friday'),
            ('saturday', 'Saturday'),
            ('sunday', 'Sunday'),
        ],
        widget=forms.CheckboxSelectMultiple,
        label="Select days this call duty applies to"
    )
    
    # Date range for this assignment
    start_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), label="Start Date")
    end_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), label="End Date")
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError("End date must be after start date")
        
        # Ensure at least one staff member is assigned
        if not any([
            cleaned_data.get('first_call_staff'),
            cleaned_data.get('second_call_staff'),
            cleaned_data.get('third_call_staff')
        ]):
            raise forms.ValidationError("Please assign at least one staff member to a call position")
        
        # Ensure at least one day is selected
        if not cleaned_data.get('call_days'):
            raise forms.ValidationError("Please select at least one day for this call duty assignment")

class PatternInstructionForm(forms.Form):
    """Form for pattern-based instructions"""
    title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    staff = forms.ModelMultipleChoiceField(
        queryset=Staff.objects.filter(is_active=True),
        widget=forms.SelectMultiple(attrs={
            'class': 'form-select', 
            'size': '6',
            'data-live-search': 'true'
        })
    )
    priority = forms.ChoiceField(
        choices=SchedulingInstruction.PRIORITY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    pattern = forms.CharField(
        max_length=50,
        help_text="e.g., 'M M M O O' for 3 mornings, 2 off days repeating",
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    repeat_pattern = forms.BooleanField(
        initial=True, 
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    start_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}))
    end_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}))

class BalanceInstructionForm(forms.Form):
    """Form for workload balance instructions"""
    title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    staff = forms.ModelMultipleChoiceField(
        queryset=Staff.objects.filter(is_active=True),
        widget=forms.SelectMultiple(attrs={
            'class': 'form-select', 
            'size': '6',
            'data-live-search': 'true'
        })
    )
    priority = forms.ChoiceField(
        choices=SchedulingInstruction.PRIORITY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    balance_type = forms.ChoiceField(
        choices=[
            ('hours', 'Equal Hours Distribution'),
            ('weekends', 'Weekend Work Balance'),
            ('shifts', 'Shift Type Balance'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    target_value = forms.IntegerField(
        help_text="Target maximum hours or weekend days per staff member",
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )

class ConstraintInstructionForm(forms.Form):
    """Form for scheduling constraints"""
    title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    staff = forms.ModelMultipleChoiceField(
        queryset=Staff.objects.filter(is_active=True), 
        required=False,
        widget=forms.SelectMultiple(attrs={
            'class': 'form-select', 
            'size': '6',
            'data-live-search': 'true'
        })
    )
    priority = forms.ChoiceField(
        choices=SchedulingInstruction.PRIORITY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    constraint_type = forms.ChoiceField(
        choices=[
            ('max_consecutive', 'Maximum Consecutive Days'),
            ('min_rest', 'Minimum Rest Hours Between Shifts'),
            ('max_hours_week', 'Maximum Hours Per Week'),
            ('no_night_morning', 'No Night to Morning Shift'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    constraint_value = forms.IntegerField(
        help_text="Value for the constraint (e.g., maximum days, minimum hours)",
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
