from django.urls import path

from .views import (
    AssignmentListView,
    AssignmentView,
    DepartmentServiceListView,
    GeneralView,
    OccurrenceAssignmentView,
    OccurrencServiceListView,
    RedirectToLastDepServiceView,
    RedirectYearView,
    ServiceRequestView,
    YearSSEView,
    YearView,
)

urlpatterns = [
    path("", RedirectYearView.as_view(), name="redirect-year-view"),
    path("<int:year>", YearView.as_view(), name="year-view"),
    path("<uuid:service>", ServiceRequestView.as_view(), name="service-request"),
    path(
        "occurrence/<str:course>/<int:year>/<str:semester>",
        OccurrencServiceListView.as_view(),
        name="occurrence"
    ),
    path(
        "<uuid:service>/assignments",
        AssignmentListView.as_view(),
        name="assignment-list"
    ),
    path(
        "<uuid:service>/create",
        OccurrenceAssignmentView.as_view(),
        name="assignment"
    ),
    path(
        "assignments/<uuid:assignment>",
        AssignmentView.as_view(),
        name="assignment"
    ),
    path("general/<int:year>", GeneralView.as_view(), name="general-year-view"),
    path("<int:year>/stream-sse/", YearSSEView.as_view(), name="stream-sse"),
    path("department/<str:department>/", RedirectToLastDepServiceView.as_view(), name="department-service-list-redirect"),
    path("department/<str:department>/<int:year>/<str:semester>", DepartmentServiceListView.as_view(), name="department-service-list"),
] 
