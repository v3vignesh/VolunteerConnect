from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from roster.models import User, Zone, Event, Shift
class Command(BaseCommand):
    help = "Create synthetic demo users, event, zone and shifts."
    def handle(self,*args,**kwargs):
        admin,_=User.objects.get_or_create(username="organizer",defaults={"role":"ORGANIZER","email":"organizer@example.test","display_name":"Demo Organizer"})
        if not admin.has_usable_password(): admin.set_password("DemoPass123!"); admin.save()
        vol,_=User.objects.get_or_create(username="volunteer",defaults={"role":"VOLUNTEER","email":"volunteer@example.test","display_name":"Demo Volunteer"})
        if not vol.has_usable_password(): vol.set_password("DemoPass123!"); vol.save()
        zone,_=Zone.objects.get_or_create(name="Central Zone",defaults={"lead":admin})
        start=timezone.now()+timedelta(days=2)
        event,_=Event.objects.get_or_create(title="Community Connect Day",defaults={"description":"Synthetic demonstration event","location_label":"Community Hall","starts_at":start,"ends_at":start+timedelta(hours=8),"published":True,"created_by":admin})
        for i,(title,capacity) in enumerate([("Welcome Desk",5),("Food Distribution",8),("Registration Support",4)]):
            Shift.objects.get_or_create(event=event,zone=zone,title=title,defaults={"starts_at":start+timedelta(hours=i*2),"ends_at":start+timedelta(hours=i*2+2),"capacity":capacity,"published":True})
        self.stdout.write(self.style.SUCCESS("Demo data ready. organizer / DemoPass123! ; volunteer / DemoPass123!"))
