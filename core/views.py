from functools import wraps
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ClientRegisterForm, StaffCreateForm
from .models import (ClientProfile, CollectionLog, CustomUser,
                     PaymentHistory, ServiceRequest)


# ---------- role guards ----------
def role_required(*roles):
    def deco(view):
        @wraps(view)
        @login_required
        def wrapper(request, *a, **kw):
            if request.user.role not in roles:
                return HttpResponseForbidden("Not allowed")
            return view(request, *a, **kw)
        return wrapper
    return deco


ops_only = role_required("ADMIN", "STAFF")
admin_only = role_required("ADMIN")
client_only = role_required("CLIENT")


# ---------- public ----------
def landing(request):
    return render(request, "core/landing.html")


class RoleLoginView(LoginView):
    template_name = "core/login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        return "/dashboard/collections/" if self.request.user.is_ops else "/portal/"


# ---------- staff / admin ----------
@ops_only
def collections(request):
    day = request.GET.get("date") or timezone.localdate().isoformat()
    logs = CollectionLog.objects.filter(scheduled_date=day).select_related("client")
    return render(request, "core/collections.html", {"logs": logs, "day": day})


@ops_only
@require_POST
def generate_schedule(request):
    """Create a PENDING log for every active client on the chosen date."""
    day = request.POST["date"]
    for c in ClientProfile.objects.filter(is_active_contract=True):
        CollectionLog.objects.get_or_create(client=c, scheduled_date=day)
    return redirect(f"/dashboard/collections/?date={day}")


@ops_only
@require_POST
def toggle_collection(request, pk):
    log = get_object_or_404(CollectionLog, pk=pk)
    if log.status == CollectionLog.Status.COLLECTED:
        log.status, log.collected_at, log.collected_by = CollectionLog.Status.PENDING, None, None
    else:
        log.status = CollectionLog.Status.COLLECTED
        log.collected_at, log.collected_by = timezone.now(), request.user
    log.save()
    return render(request, "core/partials/collection_row.html", {"log": log})


@admin_only
def staff_create(request):
    form = StaffCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("staff_create")
    return render(request, "core/staff_create.html", {"form": form})


@admin_only
def check_username(request):
    name = request.GET.get("username", "").strip()
    if not name:
        return HttpResponse("")
    if CustomUser.objects.filter(username__iexact=name).exists():
        return HttpResponse('<span class="text-red-600 text-sm">Username taken</span>')
    return HttpResponse('<span class="text-green-600 text-sm">Available</span>')


@ops_only
def client_register(request):
    form = ClientRegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("client_register")
    return render(request, "core/client_register.html", {"form": form})


# ---------- client portal ----------
@client_only
def portal_home(request):
    profile = getattr(request.user, "client_profile", None)
    next_pickup = None
    if profile:
        next_pickup = profile.collections.filter(
            status="PENDING", scheduled_date__gte=timezone.localdate()
        ).order_by("scheduled_date").first()
    return render(request, "core/portal_home.html", {"profile": profile, "next_pickup": next_pickup})


@client_only
def portal_history(request):
    return render(request, "core/portal_history.html")


@client_only
def tab_collections(request):
    logs = CollectionLog.objects.filter(client__user=request.user).select_related("collected_by")[:50]
    return render(request, "core/partials/tab_collections.html", {"logs": logs})


@client_only
def tab_payments(request):
    profile = getattr(request.user, "client_profile", None)
    if not profile:
        return HttpResponse("<p class='text-gray-500'>No client profile linked.</p>")
    payments = profile.payments.all()
    period = timezone.localdate().strftime("%B %Y")
    paid = profile.paid_for(period)
    outstanding = max(profile.monthly_fee - paid, 0)
    return render(request, "core/partials/tab_payments.html",
                  {"payments": payments, "period": period, "paid": paid, "outstanding": outstanding})


@client_only
@require_POST
def report_missed(request):
    profile = getattr(request.user, "client_profile", None)
    msg = request.POST.get("message", "").strip()
    if not profile:
        return HttpResponse('<p class="text-red-600">No client profile linked to your login.</p>')
    if not msg:
        return HttpResponse('<p class="text-red-600">Please describe the problem.</p>')
    ServiceRequest.objects.create(client=profile, message=msg)
    return HttpResponse('<p class="text-green-700 font-medium">Thanks, we have received your report and will respond shortly.</p>')
