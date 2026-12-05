from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Zone, Event, Shift, Signup, Attendance, Announcement, AuditLog
@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("VolunteerConnect", {"fields":("role","display_name")}),)
    list_display = ("username","display_name","email","role","is_staff")
admin.site.register([Zone,Event,Shift,Signup,Attendance,Announcement,AuditLog])
