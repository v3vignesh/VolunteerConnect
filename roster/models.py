from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q
from django.utils import timezone

class User(AbstractUser):
    class Role(models.TextChoices):
        VOLUNTEER = "VOLUNTEER", "Volunteer"
        ORGANIZER = "ORGANIZER", "Organizer"
        ZONE_LEAD = "ZONE_LEAD", "Zone lead"
        ADMIN = "ADMIN", "Administrator"
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.VOLUNTEER)
    display_name = models.CharField(max_length=100, blank=True)
    def __str__(self):
        return self.display_name or self.username

class Zone(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    lead = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="led_zones")
    def __str__(self): return self.name

class Event(models.Model):
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    location_label = models.CharField(max_length=160, blank=True)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    published = models.BooleanField(default=False)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="created_events")
    created_at = models.DateTimeField(auto_now_add=True)
    def clean(self):
        from django.core.exceptions import ValidationError
        if self.ends_at <= self.starts_at:
            raise ValidationError("Event end must be after its start.")
    def __str__(self): return self.title

class Shift(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="shifts")
    zone = models.ForeignKey(Zone, on_delete=models.PROTECT, related_name="shifts")
    title = models.CharField(max_length=140)
    description = models.TextField(blank=True)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    capacity = models.PositiveIntegerField()
    required_role = models.CharField(max_length=80, blank=True, help_text="Optional skill/role requirement")
    published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["starts_at"]
        constraints = [models.CheckConstraint(condition=Q(capacity__gte=1), name="shift_capacity_positive")]
    def __str__(self): return f"{self.title} — {self.event.title}"
    @property
    def reserved_count(self):
        return self.signups.filter(status__in=["PENDING", "APPROVED"]).count()
    @property
    def vacancies(self): return max(0, self.capacity - self.reserved_count)

class Signup(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name="signups")
    volunteer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="signups")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    note = models.CharField(max_length=250, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["shift", "volunteer"], name="unique_volunteer_shift"),
        ]
        ordering = ["-created_at"]

class Attendance(models.Model):
    signup = models.OneToOneField(Signup, on_delete=models.CASCADE, related_name="attendance")
    checked_in_at = models.DateTimeField(default=timezone.now)
    marked_by = models.ForeignKey(User, on_delete=models.PROTECT)
    note = models.CharField(max_length=250, blank=True)

class Announcement(models.Model):
    event = models.ForeignKey(Event, null=True, blank=True, on_delete=models.CASCADE, related_name="announcements")
    shift = models.ForeignKey(Shift, null=True, blank=True, on_delete=models.CASCADE, related_name="announcements")
    title = models.CharField(max_length=140)
    message = models.TextField()
    created_by = models.ForeignKey(User, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

class AuditLog(models.Model):
    actor = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=80)
    object_type = models.CharField(max_length=80)
    object_id = models.PositiveIntegerField()
    old_state = models.JSONField(default=dict, blank=True)
    new_state = models.JSONField(default=dict, blank=True)
    result = models.CharField(max_length=20, default="SUCCESS")
    detail = models.CharField(max_length=250, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ["-created_at"]
