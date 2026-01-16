from django.urls import path

from .views import (
    RedirectToLastTeacherListView,
    RedirectToLastTeacherView,
    TeacherDetailView,
    TeacherListView,
    TeacherView,
)

urlpatterns = [
    path("", RedirectToLastTeacherListView.as_view(), name="teacher-list-redirect"),
    path("<int:year>", TeacherListView.as_view(), name="teacher-list"),
    path("<uuid:pk>", TeacherView.as_view(), name="teacher"),
    path("<uuid:pk>/last", RedirectToLastTeacherView.as_view(), name="teacher-redirect"),
    path("<uuid:pk>/<int:year>", TeacherDetailView.as_view(), name="teacher-detail")  
]
