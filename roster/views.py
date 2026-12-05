from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q, Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .models import Event, Shift, Signup, Announcement, AuditLog, User
from .forms import EventForm, ShiftForm
from .services import create_signup, change_signup_status, BookingError

def can_manage(user):
    return user.is_authenticated and user.role in [User.Role.ORGANIZER, User.Role.ZONE_LEAD, User.Role.ADMIN]

@login_required
def dashboard(request):
    now = timezone.now()
    shifts = Shift.objects.filter(published=True, event__published=True, ends_at__gte=now).select_related("event","zone")
    if request.user.role == User.Role.VOLUNTEER:
        my_signups = Signup.objects.filter(volunteer=request.user).select_related("shift","shift__event","shift__zone")
    else:
        my_signups = Signup.objects.select_related("volunteer","shift").order_by("-created_at")[:8]
    context = {
        "shifts": shifts[:6],
        "my_signups": my_signups[:8],
        "shift_count": shifts.count(),
        "pending_count": Signup.objects.filter(status="PENDING").count() if can_manage(request.user) else Signup.objects.filter(volunteer=request.user,status="PENDING").count(),
        "volunteer_count": User.objects.filter(role=User.Role.VOLUNTEER).count() if can_manage(request.user) else 0,
        "audit": AuditLog.objects.select_related("actor")[:6] if can_manage(request.user) else [],
    }
    return render(request,"roster/dashboard.html",context)

@login_required
def shift_list(request):
    qs = Shift.objects.filter(published=True,event__published=True).select_related("event","zone")
    q = request.GET.get("q","").strip()
    if q: qs = qs.filter(Q(title__icontains=q)|Q(event__title__icontains=q)|Q(zone__name__icontains=q))
    date_filter = request.GET.get("date")
    if date_filter: qs = qs.filter(starts_at__date=date_filter)
    return render(request,"roster/shift_list.html",{"shifts":qs,"q":q})

@login_required
def shift_detail(request, pk):
    shift = get_object_or_404(Shift.objects.select_related("event","zone"),pk=pk)
    signup = Signup.objects.filter(shift=shift,volunteer=request.user).first()
    return render(request,"roster/shift_detail.html",{"shift":shift,"signup":signup})

@login_required
def signup(request, pk):
    if request.method != "POST": return redirect("shift_detail",pk=pk)
    try:
        create_signup(user=request.user,shift_id=pk,note=request.POST.get("note","")[:250])
        messages.success(request,"Registration submitted. A coordinator will review it.")
    except (BookingError, Shift.DoesNotExist) as exc:
        messages.error(request,str(exc))
    return redirect("shift_detail",pk=pk)

@login_required
def withdraw(request, pk):
    if request.method != "POST": return redirect("dashboard")
    item = get_object_or_404(Signup,pk=pk,volunteer=request.user)
    try:
        change_signup_status(actor=request.user,signup_id=item.pk,status=Signup.Status.WITHDRAWN)
        messages.success(request,"Your registration was withdrawn.")
    except BookingError as exc: messages.error(request,str(exc))
    return redirect("dashboard")

@login_required
def manage_signup(request, pk, action):
    if not can_manage(request.user): raise PermissionDenied
    if request.method != "POST": return redirect("dashboard")
    status_map = {"approve":Signup.Status.APPROVED,"reject":Signup.Status.REJECTED}
    if action not in status_map: raise PermissionDenied
    try:
        change_signup_status(actor=request.user,signup_id=pk,status=status_map[action])
        messages.success(request,f"Registration {action}d.")
    except BookingError as exc: messages.error(request,str(exc))
    return redirect(request.META.get("HTTP_REFERER","dashboard"))

@login_required
def create_event(request):
    if not can_manage(request.user): raise PermissionDenied
    form = EventForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        event = form.save(commit=False); event.created_by=request.user; event.save()
        AuditLog.objects.create(actor=request.user,action="EVENT_CREATE",object_type="Event",object_id=event.pk,new_state={"title":event.title})
        messages.success(request,"Event created."); return redirect("dashboard")
    return render(request,"roster/form.html",{"form":form,"heading":"Create event"})

@login_required
def create_shift(request):
    if not can_manage(request.user): raise PermissionDenied
    form = ShiftForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        shift = form.save()
        AuditLog.objects.create(actor=request.user,action="SHIFT_CREATE",object_type="Shift",object_id=shift.pk,new_state={"capacity":shift.capacity})
        messages.success(request,"Shift published."); return redirect("shift_detail",pk=shift.pk)
    return render(request,"roster/form.html",{"form":form,"heading":"Create shift"})

@login_required
def live_state(request):
    now = timezone.now()
    shifts = Shift.objects.filter(published=True,event__published=True,ends_at__gte=now).select_related("event","zone").order_by("starts_at")[:30]
    data = [{
        "id":s.pk,"title":s.title,"event":s.event.title,"zone":s.zone.name,
        "starts":s.starts_at.strftime("%d %b, %I:%M %p"),"capacity":s.capacity,
        "reserved":s.reserved_count,"vacancies":s.vacancies
    } for s in shifts]
    latest = AuditLog.objects.order_by("-created_at").values_list("created_at",flat=True).first()
    return JsonResponse({"shifts":data,"server_time":timezone.now().isoformat(),"last_change":latest.isoformat() if latest else None})

@login_required
def audit_log(request):
    if not can_manage(request.user): raise PermissionDenied
    logs = AuditLog.objects.select_related("actor")[:200]
    return render(request,"roster/audit.html",{"logs":logs})

@login_required
def announcements(request):
    items = Announcement.objects.select_related("created_by").order_by("-created_at")[:50]
    return render(request,"roster/announcements.html",{"items":items})
