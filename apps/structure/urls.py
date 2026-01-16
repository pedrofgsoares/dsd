from django.urls import path

from .views import (
    DepartmentListView,
    DepartmentView,
    InstitutionListView,
    InstitutionView,
)

urlpatterns = [
    path("departments/", DepartmentListView.as_view(), name="department-list"),
    path("institutions/", InstitutionListView.as_view(), name="institution-list"),
    path("institutions/<uuid:institution>", InstitutionView.as_view(), name="institution"),
    path("departments/<uuid:department>", DepartmentView.as_view(), name="department"),
]
