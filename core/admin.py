from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, ClientProfile, CollectionLog, PaymentHistory, ServiceRequest


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Role", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Role", {"fields": ("role",)}),)
    list_display = ("username", "role", "is_active")


for m in (ClientProfile, CollectionLog, PaymentHistory, ServiceRequest):
    admin.site.register(m)
