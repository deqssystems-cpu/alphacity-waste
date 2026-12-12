from django.contrib.auth.views import LogoutView
from django.urls import path
from . import views as v

urlpatterns = [
    path("", v.landing, name="landing"),
    path("login/", v.RoleLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),

    path("dashboard/collections/", v.collections, name="collections"),
    path("dashboard/collections/generate/", v.generate_schedule, name="generate_schedule"),
    path("dashboard/collections/<int:pk>/toggle/", v.toggle_collection, name="toggle_collection"),
    path("dashboard/staff/create/", v.staff_create, name="staff_create"),
    path("dashboard/staff/check-username/", v.check_username, name="check_username"),
    path("dashboard/clients/register/", v.client_register, name="client_register"),

    path("portal/", v.portal_home, name="portal_home"),
    path("portal/history/", v.portal_history, name="portal_history"),
    path("portal/history/collections/", v.tab_collections, name="tab_collections"),
    path("portal/history/payments/", v.tab_payments, name="tab_payments"),
    path("portal/report-missed/", v.report_missed, name="report_missed"),
]
