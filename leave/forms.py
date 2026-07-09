from django import forms
from .models import LeaveRequest, LeaveType, Holiday
from django.contrib.auth.models import User
from .models import EmployeeProfile, Department
from datetime import date
import re


class LeaveRequestForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ['leave_type', 'start_date', 'end_date', 'reason']

        widgets = {
            'leave_type': forms.Select(attrs={
                'class': 'form-control'
            }),

            'start_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control',
                'min': date.today().strftime('%Y-%m-%d')
            }),

            'end_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control',
                'min': date.today().strftime('%Y-%m-%d')
            }),

            'reason': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Enter reason for leave'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')

        if start_date and start_date < date.today():
            self.add_error('start_date', "Start date cannot be in the past.")

        if end_date and end_date < date.today():
            self.add_error('end_date', "End date cannot be in the past.")

        if start_date and end_date:
            if end_date < start_date:
                self.add_error('end_date', "End date cannot be before start date.")

        return cleaned_data



class EmployeeRegistrationForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter username'
        })
    )

    password = forms.CharField(
        min_length=6,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter password'
        })
    )

    first_name = forms.CharField(
        min_length=2,
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter first name'
        })
    )

    last_name = forms.CharField(
        min_length=2,
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter last name'
        })
    )

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter email'
        })
    )

    employee_id = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Example: EMP001',
            'maxlength': '20'
        })
    )

    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    designation = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter designation'
        })
    )

    phone = forms.CharField(
        max_length=10,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '10 digit phone number',
            'maxlength': '10',
            'inputmode': 'numeric',
            'pattern': '[0-9]{10}',
            'oninput': "this.value = this.value.replace(/[^0-9]/g, '')"
        })
    )

    joining_date = forms.DateField(
        input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={
                'type': 'date',
                'class': 'form-control'
            }
        )
    )

    def clean_username(self):
        username = self.cleaned_data.get('username')

        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Username already exists.")

        return username

    def clean_first_name(self):
        first_name = self.cleaned_data.get('first_name')

        if any(char.isdigit() for char in first_name):
            raise forms.ValidationError("First name should not contain numbers.")

        if len(first_name.strip()) < 2:
            raise forms.ValidationError("First name must be at least 2 characters long.")

        return first_name

    def clean_last_name(self):
        last_name = self.cleaned_data.get('last_name')

        if any(char.isdigit() for char in last_name):
            raise forms.ValidationError("Last name should not contain numbers.")

        if len(last_name.strip()) < 2:
            raise forms.ValidationError("Last name must be at least 2 characters long.")

        return last_name

    def clean_email(self):
        email = self.cleaned_data.get('email')

        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Email already exists.")

        return email

    def clean_employee_id(self):
        employee_id = self.cleaned_data.get('employee_id')

        if EmployeeProfile.objects.filter(employee_id=employee_id).exists():
            raise forms.ValidationError("Employee ID already exists.")

        if not re.match(r'^EMP\d+$', employee_id):
            raise forms.ValidationError("Employee ID must be in the format EMP001.")

        return employee_id

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')

        if not phone:
            raise forms.ValidationError("Phone number is required.")

        if not phone.isdigit():
            raise forms.ValidationError("Phone number should contain only digits.")

        if len(phone) != 10:
            raise forms.ValidationError("Phone number must be exactly 10 digits.")

        if len(set(phone)) == 1:
            raise forms.ValidationError("Phone number cannot have all same digits.")

        if EmployeeProfile.objects.filter(phone=phone).exists():
            raise forms.ValidationError("Phone number already exists.")

        return phone

    def clean_joining_date(self):
        joining_date = self.cleaned_data.get('joining_date')

        if joining_date and joining_date > date.today():
            raise forms.ValidationError("Joining date cannot be in the future.")

        return joining_date
    
class LeaveTypeForm(forms.ModelForm):
    class Meta:
        model = LeaveType
        fields = ['name', 'total_days', 'description']

        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'total_days': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

        labels = {
            'name': 'Leave Type Name',
            'total_days': 'Total Days',
            'description': 'Description',
        }


class HolidayForm(forms.ModelForm):
    class Meta:
        model = Holiday
        fields = ['name', 'date', 'description']

        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

        labels = {
            'name': 'Holiday Name',
            'date': 'Holiday Date',
            'description': 'Description',
        }

class EmployeeEditForm(forms.Form):
    def __init__(self, *args, **kwargs):
        self.employee = kwargs.pop('employee', None)
        super().__init__(*args, **kwargs)

    first_name = forms.CharField(
        min_length=2,
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control'
        })
    )

    last_name = forms.CharField(
        min_length=2,
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control'
        })
    )

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control'
        })
    )

    employee_id = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'maxlength': '20'
        })
    )

    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    designation = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control'
        })
    )

    phone = forms.CharField(
    max_length=10,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '10 digit phone number',
            'maxlength': '10',
            'inputmode': 'numeric',
            'pattern': '[0-9]{10}',
            'oninput': "this.value = this.value.replace(/[^0-9]/g, '')"
        })
    )

    joining_date = forms.DateField(
        input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={
                'type': 'date',
                'class': 'form-control'
            }
        )
    )

    def clean_first_name(self):
        first_name = self.cleaned_data.get('first_name')

        if any(char.isdigit() for char in first_name):
            raise forms.ValidationError("First name should not contain numbers.")

        if len(first_name.strip()) < 2:
            raise forms.ValidationError("First name must be at least 2 characters long.")

        return first_name

    def clean_last_name(self):
        last_name = self.cleaned_data.get('last_name')

        if any(char.isdigit() for char in last_name):
            raise forms.ValidationError("Last name should not contain numbers.")

        if len(last_name.strip()) < 2:
            raise forms.ValidationError("Last name must be at least 2 characters long.")

        return last_name

    def clean_email(self):
        email = self.cleaned_data.get('email')

        if self.employee:
            if User.objects.exclude(id=self.employee.user.id).filter(email=email).exists():
                raise forms.ValidationError("Email already exists.")

        return email

    def clean_employee_id(self):
        employee_id = self.cleaned_data.get('employee_id')

        if not re.match(r'^EMP\d+$', employee_id):
            raise forms.ValidationError("Employee ID must be in the format EMP001.")

        if self.employee:
            if EmployeeProfile.objects.exclude(id=self.employee.id).filter(employee_id=employee_id).exists():
                raise forms.ValidationError("Employee ID already exists.")

        return employee_id

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')

        if not phone:
            raise forms.ValidationError("Phone number is required.")

        if not phone.isdigit():
            raise forms.ValidationError("Phone number should contain only digits.")

        if len(phone) != 10:
            raise forms.ValidationError("Phone number must be exactly 10 digits.")

        if len(set(phone)) == 1:
            raise forms.ValidationError("Phone number cannot have all same digits.")

        if self.employee:
            if EmployeeProfile.objects.exclude(id=self.employee.id).filter(phone=phone).exists():
                raise forms.ValidationError("Phone number already exists.")

        return phone

    def clean_joining_date(self):
        joining_date = self.cleaned_data.get('joining_date')

        if joining_date and joining_date > date.today():
            raise forms.ValidationError("Joining date cannot be in the future.")

        return joining_date

def clean_phone(self):
    phone = self.cleaned_data.get('phone')

    if phone:
        if not phone.isdigit():
            raise forms.ValidationError("Phone number should contain only digits.")

        if len(phone) != 10:
            raise forms.ValidationError("Phone number must be exactly 10 digits.")

    return phone