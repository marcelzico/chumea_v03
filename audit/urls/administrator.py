# audit/urls/administrator.py

from django.urls import path

from audit.views.administrator import (
    AuditLogAdministratorListView,
    AuditLogAdministratorDetailView,
)

app_name = 'audit_admin'

urlpatterns = [
    path('', AuditLogAdministratorListView.as_view(), name='log_list'),
    path('<uuid:pk>/', AuditLogAdministratorDetailView.as_view(), name='log_detail'),
]

