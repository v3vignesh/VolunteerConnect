from django.urls import path
from . import views
urlpatterns = [
 path("",views.dashboard,name="dashboard"),
 path("shifts/",views.shift_list,name="shift_list"),
 path("shifts/<int:pk>/",views.shift_detail,name="shift_detail"),
 path("shifts/<int:pk>/signup/",views.signup,name="signup"),
 path("signup/<int:pk>/withdraw/",views.withdraw,name="withdraw"),
 path("signup/<int:pk>/<str:action>/",views.manage_signup,name="manage_signup"),
 path("events/new/",views.create_event,name="create_event"),
 path("shifts/new/",views.create_shift,name="create_shift"),
 path("api/live/",views.live_state,name="live_state"),
 path("audit/",views.audit_log,name="audit_log"),
 path("announcements/",views.announcements,name="announcements"),
]
