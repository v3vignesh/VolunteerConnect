from datetime import timedelta
from django.test import TestCase, Client
from django.utils import timezone
from django.urls import reverse
from .models import User, Zone, Event, Shift, Signup, AuditLog
from .services import create_signup, change_signup_status, BookingError

class BookingRulesTests(TestCase):
    def setUp(self):
        self.vol = User.objects.create_user("volunteer",password="StrongPass123!",role="VOLUNTEER")
        self.org = User.objects.create_user("organizer",password="StrongPass123!",role="ORGANIZER")
        self.zone = Zone.objects.create(name="Central")
        now=timezone.now()+timedelta(days=1)
        self.event=Event.objects.create(title="Community Day",starts_at=now,ends_at=now+timedelta(hours=8),published=True,created_by=self.org)
        self.shift=Shift.objects.create(event=self.event,zone=self.zone,title="Welcome desk",starts_at=now,ends_at=now+timedelta(hours=2),capacity=1)
    def test_signup_reserves_last_seat(self):
        create_signup(user=self.vol,shift_id=self.shift.pk)
        self.assertEqual(self.shift.vacancies,0)
        with self.assertRaises(BookingError):
            create_signup(user=User.objects.create_user("other",password="StrongPass123!"),shift_id=self.shift.pk)
    def test_duplicate_signup_blocked(self):
        create_signup(user=self.vol,shift_id=self.shift.pk)
        with self.assertRaises(BookingError): create_signup(user=self.vol,shift_id=self.shift.pk)
    def test_overlapping_shift_blocked(self):
        create_signup(user=self.vol,shift_id=self.shift.pk)
        other=Shift.objects.create(event=self.event,zone=self.zone,title="Crowd support",
            starts_at=self.shift.starts_at+timedelta(minutes=30),ends_at=self.shift.ends_at+timedelta(hours=1),capacity=3)
        with self.assertRaises(BookingError): create_signup(user=self.vol,shift_id=other.pk)
    def test_approval_and_audit(self):
        signup=create_signup(user=self.vol,shift_id=self.shift.pk)
        change_signup_status(actor=self.org,signup_id=signup.pk,status=Signup.Status.APPROVED)
        signup.refresh_from_db()
        self.assertEqual(signup.status,"APPROVED")
        self.assertTrue(AuditLog.objects.filter(action="SIGNUP_STATUS").exists())
    def test_permission_denied_for_volunteer_management(self):
        client=Client(); client.force_login(self.vol)
        response=client.post(reverse("manage_signup",args=[999,"approve"]))
        self.assertEqual(response.status_code,403)
