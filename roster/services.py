from django.db import transaction, IntegrityError
from django.db.models import Q
from .models import Shift, Signup, AuditLog

class BookingError(Exception): pass

@transaction.atomic
def create_signup(*, user, shift_id, note=""):
    # Lock the shift row on databases that support SELECT FOR UPDATE (e.g. PostgreSQL).
    shift = Shift.objects.select_for_update().select_related("event").get(pk=shift_id, published=True, event__published=True)
    existing = Signup.objects.filter(shift=shift, volunteer=user).first()
    if existing and existing.status in [Signup.Status.PENDING, Signup.Status.APPROVED]:
        raise BookingError("You already have an active registration for this shift.")
    # A volunteer cannot hold two active shifts whose times overlap.
    clash = Signup.objects.filter(
        volunteer=user, status__in=[Signup.Status.PENDING, Signup.Status.APPROVED],
        shift__starts_at__lt=shift.ends_at, shift__ends_at__gt=shift.starts_at
    ).exclude(shift=shift).exists()
    if clash:
        raise BookingError("This shift overlaps with another active assignment.")
    # Count reservations inside the transaction; pending signups reserve a seat too.
    active = Signup.objects.filter(shift=shift, status__in=[Signup.Status.PENDING, Signup.Status.APPROVED]).count()
    if active >= shift.capacity:
        raise BookingError("This shift is full. Refresh and choose another shift.")
    if existing:
        old = existing.status
        existing.status = Signup.Status.PENDING
        existing.note = note
        existing.save(update_fields=["status","note","updated_at"])
        signup = existing
    else:
        old = None
        try:
            signup = Signup.objects.create(shift=shift, volunteer=user, note=note)
        except IntegrityError:
            raise BookingError("A registration already exists. Refresh the page.")
    AuditLog.objects.create(actor=user, action="SIGNUP", object_type="Signup", object_id=signup.pk,
        old_state={"status": old}, new_state={"status": signup.status}, detail=f"Shift {shift.pk}")
    return signup

@transaction.atomic
def change_signup_status(*, actor, signup_id, status):
    signup = Signup.objects.select_for_update().select_related("shift","volunteer").get(pk=signup_id)
    if status not in [Signup.Status.APPROVED, Signup.Status.REJECTED, Signup.Status.WITHDRAWN]:
        raise BookingError("Invalid status transition.")
    if status == Signup.Status.APPROVED:
        other = Signup.objects.filter(volunteer=signup.volunteer, status=Signup.Status.APPROVED,
            shift__starts_at__lt=signup.shift.ends_at, shift__ends_at__gt=signup.shift.starts_at).exclude(pk=signup.pk).exists()
        if other: raise BookingError("Cannot approve: volunteer has an overlapping approved shift.")
        count = Signup.objects.filter(shift=signup.shift, status__in=[Signup.Status.PENDING, Signup.Status.APPROVED]).exclude(pk=signup.pk).count()
        if count >= signup.shift.capacity: raise BookingError("Cannot approve: shift capacity has been reached.")
    old = signup.status
    signup.status = status
    signup.save(update_fields=["status","updated_at"])
    AuditLog.objects.create(actor=actor, action="SIGNUP_STATUS", object_type="Signup", object_id=signup.pk,
        old_state={"status": old}, new_state={"status": status}, detail=f"Volunteer {signup.volunteer_id}")
    return signup
