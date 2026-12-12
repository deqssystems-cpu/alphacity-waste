import re
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Sum


def normalize_phone(raw):
    """0795624278 / 795624278 / +254 795 624 278  ->  +254795624278"""
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("0"):
        digits = "254" + digits[1:]
    elif len(digits) == 9:
        digits = "254" + digits
    return "+" + digits


class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        STAFF = "STAFF", "Staff"
        CLIENT = "CLIENT", "Client"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.CLIENT)

    @property
    def is_ops(self):
        return self.role in (self.Role.ADMIN, self.Role.STAFF)


class ClientProfile(models.Model):
    class ClientType(models.TextChoices):
        RESIDENTIAL = "RESIDENTIAL", "Residential"
        BUSINESS = "BUSINESS", "Business"

    ZONES = [
        ("TOWN_CENTRE", "Town Centre"),
        ("MARKET", "Oyugis Market area"),
        ("SIKRI", "Sikri"),
        ("WIRE", "Wire"),
        ("HIGHWAY", "Highway Zone"),
        ("OTHER", "Other"),
    ]

    user = models.OneToOneField(CustomUser, null=True, blank=True,
                                on_delete=models.SET_NULL, related_name="client_profile")
    full_name = models.CharField(max_length=120)
    client_type = models.CharField(max_length=12, choices=ClientType.choices,
                                   default=ClientType.RESIDENTIAL)
    business_name = models.CharField(max_length=150, blank=True, null=True)
    phone_number = models.CharField(max_length=16)
    estate_zone = models.CharField(max_length=20, choices=ZONES)
    specific_location_description = models.TextField(blank=True)
    monthly_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                      help_text="Billing tier (KES per month)")
    is_active_contract = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        self.phone_number = normalize_phone(self.phone_number)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.business_name or self.full_name

    def paid_for(self, period):
        total = self.payments.filter(billing_period=period).aggregate(s=Sum("amount_paid"))["s"]
        return total or 0


class CollectionLog(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        COLLECTED = "COLLECTED", "Collected"
        MISSED = "MISSED", "Missed"
        RESCHEDULED = "RESCHEDULED", "Rescheduled"

    client = models.ForeignKey(ClientProfile, on_delete=models.CASCADE, related_name="collections")
    scheduled_date = models.DateField()
    collected_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    collected_by = models.ForeignKey(CustomUser, null=True, blank=True, on_delete=models.SET_NULL)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-scheduled_date", "client__estate_zone"]
        unique_together = ("client", "scheduled_date")


class PaymentHistory(models.Model):
    class Method(models.TextChoices):
        MPESA = "M-PESA", "M-Pesa"
        CASH = "CASH", "Cash"
        BANK = "BANK_TRANSFER", "Bank transfer"

    class Status(models.TextChoices):
        PAID = "PAID", "Paid"
        PARTIAL = "PARTIAL", "Partial"
        PENDING = "PENDING", "Pending"

    client = models.ForeignKey(ClientProfile, on_delete=models.CASCADE, related_name="payments")
    billing_period = models.CharField(max_length=30, help_text='e.g. "November 2026"')
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateTimeField()
    payment_method = models.CharField(max_length=15, choices=Method.choices)
    mpesa_receipt_number = models.CharField(max_length=20, unique=True, null=True, blank=True)
    payment_status = models.CharField(max_length=10, choices=Status.choices, default=Status.PAID)

    class Meta:
        ordering = ["-payment_date"]


class ServiceRequest(models.Model):
    """Missed-pickup reports from clients."""
    client = models.ForeignKey(ClientProfile, on_delete=models.CASCADE, related_name="requests")
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)
