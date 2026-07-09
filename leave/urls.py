from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),

    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('add-employee/', views.add_employee, name='add_employee'),
    path('sync-leave-balances/', views.sync_leave_balances, name='sync_leave_balances'),

    path('employee-dashboard/', views.employee_dashboard, name='employee_dashboard'),
    path('apply-leave/', views.apply_leave, name='apply_leave'),
    path('my-leaves/', views.my_leaves, name='my_leaves'),

    path('leave-requests/', views.leave_requests, name='leave_requests'),
    path('approve-leave/<int:request_id>/', views.approve_leave, name='approve_leave'),
    path('reject-leave/<int:request_id>/', views.reject_leave, name='reject_leave'),

    path('department-report/', views.department_report, name='department_report'),

    path('leave-types/', views.leave_type_list, name='leave_type_list'),
    path('add-leave-type/', views.add_leave_type, name='add_leave_type'),

    path('holidays/', views.holiday_list, name='holiday_list'),
    path('add-holiday/', views.add_holiday, name='add_holiday'),

    path('logout/', views.logout_view, name='logout'),

    path('employees/', views.employee_list, name='employee_list'),

    path('employees/<int:employee_id>/', views.employee_detail, name='employee_detail'),
    path('employees/<int:employee_id>/edit/', views.edit_employee, name='edit_employee'),
    path('employees/<int:employee_id>/delete/', views.delete_employee, name='delete_employee'),
]