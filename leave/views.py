from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from datetime import date
from django.core.paginator import Paginator

from .models import EmployeeProfile, LeaveBalance, LeaveRequest, Department, Holiday, LeaveType
from .forms import LeaveRequestForm, EmployeeRegistrationForm, LeaveTypeForm, HolidayForm, EmployeeEditForm
from django.contrib.auth.models import User


def login_view(request):
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('admin_dashboard')
        else:
            return redirect('employee_dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            if user.is_staff:
                return redirect('admin_dashboard')
            else:
                return redirect('employee_dashboard')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'login.html')


@login_required
def admin_dashboard(request):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    total_employees = EmployeeProfile.objects.count()
    total_departments = Department.objects.count()

    pending_requests = LeaveRequest.objects.filter(status='Pending').count()
    approved_requests = LeaveRequest.objects.filter(status='Approved').count()
    rejected_requests = LeaveRequest.objects.filter(status='Rejected').count()

    recent_requests = LeaveRequest.objects.select_related(
        'employee',
        'employee__user',
        'employee__department',
        'leave_type'
    ).order_by('-applied_on')[:5]

    recent_employees = EmployeeProfile.objects.select_related(
        'user',
        'department'
    ).order_by('-id')[:5]

    departments = Department.objects.all()

    department_stats = []
    for department in departments:
        employee_count = EmployeeProfile.objects.filter(department=department).count()

        department_stats.append({
            'department': department,
            'employee_count': employee_count,
        })

    context = {
        'total_employees': total_employees,
        'total_departments': total_departments,
        'pending_requests': pending_requests,
        'approved_requests': approved_requests,
        'rejected_requests': rejected_requests,
        'recent_requests': recent_requests,
        'recent_employees': recent_employees,
        'department_stats': department_stats,
    }

    return render(request, 'admin_dashboard.html', context)

@login_required
def employee_dashboard(request):
    if request.user.is_staff:
        return redirect('admin_dashboard')

    try:
        employee = EmployeeProfile.objects.get(user=request.user)

        leave_balances = LeaveBalance.objects.filter(employee=employee)

        recent_requests = LeaveRequest.objects.filter(
            employee=employee
        ).order_by('-applied_on')[:5]

        holidays = Holiday.objects.filter(date__gte=date.today()).order_by('date')[:5]

        context = {
            'employee': employee,
            'leave_balances': leave_balances,
            'recent_requests': recent_requests,
            'holidays': holidays,
        }

        return render(request, 'employee_dashboard.html', context)

    except EmployeeProfile.DoesNotExist:
        messages.error(request, 'Employee profile not found. Please contact admin.')
        return redirect('login')


def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def apply_leave(request):
    if request.user.is_staff:
        return redirect('admin_dashboard')

    try:
        employee = EmployeeProfile.objects.get(user=request.user)
    except EmployeeProfile.DoesNotExist:
        messages.error(request, 'Employee profile not found. Please contact admin.')
        return redirect('login')

    if request.method == 'POST':
        form = LeaveRequestForm(request.POST)

        if form.is_valid():
            leave_request = form.save(commit=False)
            leave_request.employee = employee
            leave_request.status = 'Pending'

            leave_balance = LeaveBalance.objects.filter(
                employee=employee,
                leave_type=leave_request.leave_type
            ).first()

            if not leave_balance:
                messages.error(request, 'Leave balance not found for this leave type. Please contact admin.')
                return redirect('apply_leave')

            if leave_request.total_days > leave_balance.remaining_leaves:
                messages.error(request, 'You do not have enough remaining leaves for this request.')
                return redirect('apply_leave')

            duplicate_request = LeaveRequest.objects.filter(
                employee=employee,
                leave_type=leave_request.leave_type,
                start_date=leave_request.start_date,
                end_date=leave_request.end_date,
                status='Pending'
            ).exists()

            if duplicate_request:
                messages.error(request, 'You already have a pending request for the same leave type and dates.')
                return redirect('apply_leave')

            leave_request.save()

            messages.success(request, 'Leave request submitted successfully.')
            return redirect('employee_dashboard')
    else:
        form = LeaveRequestForm()

    return render(request, 'apply_leave.html', {'form': form})


@login_required
def leave_requests(request):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    status_filter = request.GET.get('status', '')
    department_filter = request.GET.get('department', '')
    search_query = request.GET.get('search', '')

    leave_requests = LeaveRequest.objects.select_related(
        'employee',
        'employee__user',
        'employee__department',
        'leave_type'
    ).all().order_by('-applied_on')

    if status_filter:
        leave_requests = leave_requests.filter(status=status_filter)

    if department_filter:
        leave_requests = leave_requests.filter(employee__department_id=department_filter)

    if search_query:
        leave_requests = leave_requests.filter(
            Q(employee__user__first_name__icontains=search_query) |
            Q(employee__user__last_name__icontains=search_query) |
            Q(employee__employee_id__icontains=search_query) |
            Q(leave_type__name__icontains=search_query)
        )

    paginator = Paginator(leave_requests, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    departments = Department.objects.all().order_by('name')

    context = {
        'leave_requests': page_obj,
        'page_obj': page_obj,
        'departments': departments,
        'status_filter': status_filter,
        'department_filter': department_filter,
        'search_query': search_query,
    }

    return render(request, 'leave_requests.html', context)

@login_required
def approve_leave(request, request_id):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    leave_request = get_object_or_404(LeaveRequest, id=request_id)

    if leave_request.status != 'Pending':
        messages.error(request, 'This leave request has already been processed.')
        return redirect('leave_requests')

    leave_balance = LeaveBalance.objects.filter(
        employee=leave_request.employee,
        leave_type=leave_request.leave_type
    ).first()

    if not leave_balance:
        messages.error(request, 'Leave balance not found for this employee and leave type.')
        return redirect('leave_requests')

    if leave_request.total_days > leave_balance.remaining_leaves:
        messages.error(request, 'Cannot approve. Employee does not have enough remaining leaves.')
        return redirect('leave_requests')

    leave_request.status = 'Approved'
    leave_request.save()

    leave_balance.used_leaves += leave_request.total_days
    leave_balance.save()

    messages.success(request, 'Leave request approved successfully.')
    return redirect('leave_requests')

@login_required
def reject_leave(request, request_id):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    leave_request = get_object_or_404(LeaveRequest, id=request_id)

    if leave_request.status != 'Pending':
        messages.error(request, 'This leave request has already been processed.')
        return redirect('leave_requests')

    leave_request.status = 'Rejected'
    leave_request.admin_comment = 'Rejected by admin.'
    leave_request.save()

    messages.success(request, 'Leave request rejected successfully.')
    return redirect('leave_requests')

@login_required
def department_report(request):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    selected_department = request.GET.get('department', '')
    selected_leave_type = request.GET.get('leave_type', '')
    search_query = request.GET.get('search', '')

    departments = Department.objects.all().order_by('name')
    leave_types = LeaveType.objects.all().order_by('name')

    leave_balances = LeaveBalance.objects.select_related(
        'employee',
        'employee__user',
        'employee__department',
        'leave_type'
    ).all().order_by('employee__employee_id')

    if selected_department:
        leave_balances = leave_balances.filter(employee__department_id=selected_department)

    if selected_leave_type:
        leave_balances = leave_balances.filter(leave_type_id=selected_leave_type)

    if search_query:
        leave_balances = leave_balances.filter(
            Q(employee__user__first_name__icontains=search_query) |
            Q(employee__user__last_name__icontains=search_query) |
            Q(employee__employee_id__icontains=search_query)
        )

    paginator = Paginator(leave_balances, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'departments': departments,
        'leave_types': leave_types,
        'leave_balances': page_obj,
        'page_obj': page_obj,
        'selected_department': selected_department,
        'selected_leave_type': selected_leave_type,
        'search_query': search_query,
    }

    return render(request, 'department_report.html', context)

@login_required
def my_leaves(request):
    if request.user.is_staff:
        return redirect('admin_dashboard')

    employee = get_object_or_404(EmployeeProfile, user=request.user)

    status_filter = request.GET.get('status', '')
    leave_type_filter = request.GET.get('leave_type', '')

    leave_requests = LeaveRequest.objects.select_related('leave_type').filter(
        employee=employee
    ).order_by('-applied_on')

    if status_filter:
        leave_requests = leave_requests.filter(status=status_filter)

    if leave_type_filter:
        leave_requests = leave_requests.filter(leave_type_id=leave_type_filter)

    paginator = Paginator(leave_requests, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    leave_types = LeaveType.objects.all().order_by('name')

    context = {
        'leave_requests': page_obj,
        'page_obj': page_obj,
        'leave_types': leave_types,
        'status_filter': status_filter,
        'leave_type_filter': leave_type_filter,
    }

    return render(request, 'my_leaves.html', context)
    
@login_required
def add_employee(request):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    if request.method == 'POST':
        form = EmployeeRegistrationForm(request.POST)

        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                password=form.cleaned_data['password'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
                email=form.cleaned_data['email']
            )

            employee = EmployeeProfile.objects.create(
                user=user,
                employee_id=form.cleaned_data['employee_id'],
                department=form.cleaned_data['department'],
                designation=form.cleaned_data['designation'],
                phone=form.cleaned_data['phone'],
                joining_date=form.cleaned_data['joining_date']
            )

            for leave_type in LeaveType.objects.all():
                LeaveBalance.objects.create(
                    employee=employee,
                    leave_type=leave_type,
                    total_leaves=leave_type.total_days,
                    used_leaves=0
                )

            messages.success(request, 'Employee added successfully.')
            return redirect('employee_list')

    else:
        form = EmployeeRegistrationForm()

    return render(request, 'add_employee.html', {
        'form': form
    })

@login_required
def leave_type_list(request):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    search_query = request.GET.get('search', '')

    leave_types = LeaveType.objects.all().order_by('name')

    if search_query:
        leave_types = leave_types.filter(name__icontains=search_query)

    paginator = Paginator(leave_types, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'leave_types': page_obj,
        'page_obj': page_obj,
        'search_query': search_query,
    }

    return render(request, 'leave_type_list.html', context)


@login_required
def add_leave_type(request):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    if request.method == 'POST':
        form = LeaveTypeForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, 'Leave type added successfully.')
            return redirect('leave_type_list')
    else:
        form = LeaveTypeForm()

    return render(request, 'add_leave_type.html', {
        'form': form
    })

@login_required
def holiday_list(request):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    search_query = request.GET.get('search', '')

    holidays = Holiday.objects.all().order_by('date')

    if search_query:
        holidays = holidays.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    paginator = Paginator(holidays, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'holidays': page_obj,
        'page_obj': page_obj,
        'search_query': search_query,
    }

    return render(request, 'holiday_list.html', context)


@login_required
def add_holiday(request):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    if request.method == 'POST':
        form = HolidayForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, 'Holiday added successfully.')
            return redirect('holiday_list')
    else:
        form = HolidayForm()

    return render(request, 'add_holiday.html', {
        'form': form
    })

@login_required
def sync_leave_balances(request):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    employees = EmployeeProfile.objects.all()
    leave_types = LeaveType.objects.all()

    created_count = 0

    for employee in employees:
        for leave_type in leave_types:
            balance_exists = LeaveBalance.objects.filter(
                employee=employee,
                leave_type=leave_type
            ).exists()

            if not balance_exists:
                LeaveBalance.objects.create(
                    employee=employee,
                    leave_type=leave_type,
                    total_leaves=leave_type.total_days,
                    used_leaves=0
                )
                created_count += 1

    messages.success(request, f'Sync completed. {created_count} leave balance records created.')
    return redirect('leave_type_list')

@login_required
def employee_list(request):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    search_query = request.GET.get('search', '')
    selected_department = request.GET.get('department', '')

    employees = EmployeeProfile.objects.select_related(
        'user',
        'department'
    ).all().order_by('employee_id')

    departments = Department.objects.all().order_by('name')

    if search_query:
        employees = employees.filter(
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(user__email__icontains=search_query) |
            Q(employee_id__icontains=search_query)
        )

    if selected_department:
        employees = employees.filter(department_id=selected_department)

    paginator = Paginator(employees, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'employees': page_obj,
        'page_obj': page_obj,
        'departments': departments,
        'search_query': search_query,
        'selected_department': selected_department,
    }

    return render(request, 'employee_list.html', context)

@login_required
def employee_detail(request, employee_id):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    employee = get_object_or_404(EmployeeProfile, id=employee_id)

    leave_balances = LeaveBalance.objects.filter(employee=employee)
    leave_requests = LeaveRequest.objects.filter(employee=employee).order_by('-applied_on')

    context = {
        'employee': employee,
        'leave_balances': leave_balances,
        'leave_requests': leave_requests,
    }

    return render(request, 'employee_detail.html', context)

@login_required
def edit_employee(request, employee_id):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    employee = get_object_or_404(EmployeeProfile, id=employee_id)
    user = employee.user

    if request.method == 'POST':
        form = EmployeeEditForm(request.POST, employee=employee)

        if form.is_valid():
            user.first_name = form.cleaned_data['first_name']
            user.last_name = form.cleaned_data['last_name']
            user.email = form.cleaned_data['email']
            user.save()

            employee.employee_id = form.cleaned_data['employee_id']
            employee.department = form.cleaned_data['department']
            employee.designation = form.cleaned_data['designation']
            employee.phone = form.cleaned_data['phone']
            employee.joining_date = form.cleaned_data['joining_date']
            employee.save()

            messages.success(request, 'Employee updated successfully.')
            return redirect('employee_detail', employee_id=employee.id)

    else:
        form = EmployeeEditForm(employee=employee, initial={
            'first_name': user.first_name,
            'last_name': user.last_name,
            'email': user.email,
            'employee_id': employee.employee_id,
            'department': employee.department,
            'designation': employee.designation,
            'phone': employee.phone,
            'joining_date': employee.joining_date.strftime('%Y-%m-%d') if employee.joining_date else '',
        })

    return render(request, 'edit_employee.html', {
        'form': form,
        'employee': employee,
    })

@login_required
def delete_employee(request, employee_id):
    if not request.user.is_staff:
        return redirect('employee_dashboard')

    employee = get_object_or_404(EmployeeProfile, id=employee_id)

    if employee.user == request.user:
        messages.error(request, 'You cannot delete your own admin account.')
        return redirect('employee_list')

    if request.method == 'POST':
        user = employee.user
        user.delete()

        messages.success(request, 'Employee deleted successfully.')
        return redirect('employee_list')

    return render(request, 'delete_employee.html', {
        'employee': employee,
    })