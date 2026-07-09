from django.contrib import admin
from .models import Department, LeaveType, Holiday, EmployeeProfile, LeaveBalance, LeaveRequest


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'description')
    search_fields = ('name',)


@admin.register(LeaveType)
class LeaveTypeAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'total_days', 'description')
    search_fields = ('name',)


@admin.register(Holiday)
class HolidayAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'date', 'description')
    search_fields = ('name',)
    list_filter = ('date',)


@admin.register(EmployeeProfile)
class EmployeeProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'employee_id', 'department', 'designation', 'phone', 'joining_date')
    search_fields = ('employee_id', 'user__username', 'user__first_name', 'user__last_name')
    list_filter = ('department',)


@admin.register(LeaveBalance)
class LeaveBalanceAdmin(admin.ModelAdmin):
    list_display = ('id', 'employee', 'leave_type', 'total_leaves', 'used_leaves', 'remaining_leaves')
    search_fields = ('employee__employee_id', 'employee__user__username')
    list_filter = ('leave_type',)


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'employee', 'leave_type', 'start_date', 'end_date', 'total_days', 'status', 'applied_on')
    search_fields = ('employee__employee_id', 'employee__user__username')
    list_filter = ('status', 'leave_type', 'start_date')