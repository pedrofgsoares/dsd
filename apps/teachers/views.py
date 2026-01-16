from urllib.parse import parse_qs

from django.contrib import messages
from django.db import IntegrityError
from django.db.models import Q, Sum
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import DetailView

from apps.external_api.factory import ApiFactory
from apps.external_api.views import PhormigaTableView
from apps.programmes.models import Semester, Year
from apps.service.models import Assignment, ServiceRequest
from apps.structure.models import Department
from apps.structure.views import PhormigaCreationsStructure

from .models import ExpectedHours, Position, State, Teacher


class PhormigaCreationsTeachers:
    def create_teacher(api, phormiga_id):
        teacher = api.get_teacher(phormiga_id)
        department = PhormigaCreationsStructure.create_department(api, teacher["unit"]["id"])
        # Has same phormiga id
        teacher_obj = Teacher.objects.filter(phormiga_id=phormiga_id).first()
        if teacher_obj:
            teacher_obj.sigarra = teacher["sigarra"]
            teacher_obj.department = department
            teacher_obj.name = teacher["name"]
            teacher_obj.email = teacher["email"]
            teacher_obj.acronym = teacher["acronym"]
            teacher_obj.category = teacher["category"]
            teacher_obj.position = teacher["position"]
            teacher_obj.state = teacher["state"]
            teacher_obj.found_on = teacher["found_on"]
            teacher_obj.save()
        else:
            # Has same sigarra id
            teacher_obj = Teacher.objects.filter(sigarra=teacher["sigarra"]).first()
            if teacher_obj:
                teacher_obj.phormiga_id = phormiga_id
                teacher_obj.department = department
                teacher_obj.name = teacher["name"]
                teacher_obj.email = teacher["email"]
                teacher_obj.acronym = teacher["acronym"]
                teacher_obj.category = teacher["category"]
                teacher_obj.position = teacher["position"]
                teacher_obj.state = teacher["state"]
                teacher_obj.found_on = teacher["found_on"]
                teacher_obj.save()
            else:
                teacher_obj = Teacher.objects.create(
                    sigarra=teacher["sigarra"],
                    phormiga_id=phormiga_id,
                    department=department,
                    name=teacher["name"],
                    email=teacher["email"],
                    acronym=teacher["acronym"],
                    category=teacher["category"],
                    position=teacher["position"],
                    state=teacher["state"],
                    found_on=teacher["found_on"]
                )
        return teacher_obj
    
class RedirectToLastTeacherView(View):
    def get(self, request, *args, **kwargs):
        teacher = self.kwargs.get("pk")
        year = request.GET.get("year")
        if not year:
            year = Year.objects.order_by("year").reverse().first()
            if not year:
                raise Http404("No editions")
        else:
            year = Year.objects.get(year=year)
        return redirect(
            "teacher-detail",
            year=year.year,
            pk=teacher,
        )

class RedirectToLastTeacherListView(View):
    def get(self, request, *args, **kwargs):
        year = request.GET.get("year")
        if not year:
            year = Year.objects.order_by("year").reverse().first()
            if not year:
                raise Http404("No editions")
        else:
            year = Year.objects.get(year=year)

        return redirect(
            "teacher-list",
            year=year.year,
        )

class TeacherView(View):
    def post(self, request, pk, *args, **kwargs):
        teacher = get_object_or_404(Teacher, pk=pk)
        teacher.name = request.POST.get('name')
        teacher.email = request.POST.get('email')
        teacher.acronym = request.POST.get('acronym')
        teacher.category = request.POST.get('category')
        teacher.position = request.POST.get('position')
        teacher.state = request.POST.get('state')
        teacher.sigarra = request.POST.get('sigarra') or None
        teacher.department_id  = request.POST.get('department') or None   
        teacher.found_on = request.POST.get('found_on')
        try:
            teacher.save()
        except IntegrityError:
            messages.error(request, "A teacher with that data already exists.")
            return redirect(request.META.get("HTTP_REFERER", "/"))
        return redirect(request.META.get('HTTP_REFERER', '/'))

    def delete(self, request, pk, *args, **kwargs):
        teacher = get_object_or_404(Teacher, id=pk)
        teacher.delete()
        response = HttpResponse()
        response['HX-Refresh'] = 'true'
        return response
    def put(self, request, pk, *args, **kwargs):
        data = parse_qs(request.body.decode('utf-8'))
        observations = data.get('observation')
        teacher = get_object_or_404(Teacher, id=pk)
        response = HttpResponse()
        if observations:
            teacher.observations = observations[0]
        else:
            teacher.observations = None
        teacher.save()
        response['HX-Refresh'] = 'true'
        return response

class TeacherListView(PhormigaTableView):
    model = Teacher
    api = ApiFactory().phormiga()

    def get_queryset(self):
        queryset = super().get_queryset() 
        year = Year.objects.get(year=self.kwargs.get("year"))
        queryset = queryset.order_by('name')
        for teacher in queryset:
            assignments = Assignment.objects.filter(teacher=teacher, service__occurrence__semester__year=year)
            teacher.total_countable = round(sum(assignment.countable_hours for assignment in assignments), 2)
            teacher.total_expected = ExpectedHours.objects.filter(
                                teacher=teacher,
                                semester__year=year  
                            ).aggregate(total=Sum('expected'))['total'] or 0
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["year"] = self.kwargs.get("year")
        context["departments"] = Department.objects.all()
        context["categories"] = Teacher.objects.exclude(category__isnull=True).values('category').distinct()
        context["years"] = Year.objects.order_by('year')
        context["positions"] = Position.choices
        context["states"] = State.choices
        return context

    def get_options(self, query):
        teachers = self.api.search_teachers(query)
        return [{"value": teacher["id"], "name": teacher["name"]} for teacher in teachers]         

    def fill_form(self, request, phormiga_id):
        teacher = self.api.get_teacher(phormiga_id)
        department = self.api.get_department(teacher["unit"]["id"])
        PhormigaCreationsStructure.create_department(self.api, teacher["unit"]["id"])
        departments = Department.objects.all()
        positions = Position.choices
        states = State.choices
        return render(request, "teachers/fill_form_teacher.html", 
                      {"name": teacher["name"], "sigarra": teacher["sigarra"], "department": department["acronym"], 
                       "email": teacher["email"], "acronym": teacher["acronym"], "category": teacher["category"],
                       "position": teacher["position"], "state": teacher["state"], "found_on": teacher["found_on"],
                       "departments": departments, "positions": positions, "states": states, "phormiga_id": phormiga_id})

    def create_element(self, request, phormiga_id):
        if (request.POST.get("department")):
            department = Department.objects.get(id=request.POST.get("department"))
        else: 
            department = None        
        try:
            Teacher.objects.create(
                sigarra=request.POST.get("sigarra") or None,
                department=department,
                phormiga_id=phormiga_id,
                name=request.POST.get("name"), 
                email=request.POST.get("email"),
                acronym=request.POST.get("acronym"),
                category=request.POST.get("category"),
                position=request.POST.get("position"),
                state=request.POST.get("state"),
                found_on=request.POST.get("found_on")
            )
        except IntegrityError:
            messages.error(request, "A teacher with the same data already exists.")
            return redirect(request.META.get("HTTP_REFERER", "/"))


class TeacherDetailView(DetailView):
    model = Teacher
    api = ApiFactory().phormiga()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        year = Year.objects.get(year=self.kwargs.get("year"))
        context["year"] = year
        context["years"] = Year.objects.order_by('year')
        context["semesters"] = Semester.objects.filter(year=year)
        teacher = Teacher.objects.get(id=self.kwargs.get("pk"))
        context["assignments"] = Assignment.objects.filter(teacher=teacher, service__occurrence__semester__year=year)
        return context

    def get(self, request, pk, year, *args, **kwargs):
        if "query" in request.GET:
            return self.render_options(request, request.GET["query"], year)

        return super().get(request, *args, **kwargs)

    def render_options(self, request, query, year):
        year = Year.objects.get(year=year)
        options = ServiceRequest.objects.filter(
            Q(occurrence__course__acronym__icontains=query) | Q(occurrence__course__name__icontains=query), 
            occurrence__semester__year=year
        )
        return render(request, "teachers/service_options.html", {"options": options})

    def post(self, request, *args, **kwargs):
        t_hours = request.POST.get("t_hours", None)
        p_hours = request.POST.get("p_hours", None)
        o_hours = request.POST.get("p_hours", None)
        teacher = Teacher.objects.get(id=self.kwargs.get("pk"))
        service = ServiceRequest.objects.get(id= request.POST.get("service"))
        Assignment.objects.update_or_create(
            service=service,
            teacher=teacher,
            defaults={
                "t_hours": t_hours,
                "p_hours": p_hours,
                "o_hours": o_hours,
            },
        )
        return redirect(request.path)

    def put(self, request, pk, year, *args, **kwargs):
        data = parse_qs(request.body.decode('utf-8'))
        year = Year.objects.get(year=year)
        teacher = get_object_or_404(Teacher, id=pk)
        for semester in Semester.objects.filter(year=year):
            hours = data.get(str(semester.id))
            if (hours):
                semester = Semester.objects.get(id=semester.id)
                ExpectedHours.objects.update_or_create(
                    teacher=teacher,
                    semester=semester,
                    defaults={"expected": hours[0]},
                )
                response = HttpResponse()
                response['HX-Refresh'] = 'true'
                messages.success(request, "Expected hours updated successfully.")
                return response
        return HttpResponse()
