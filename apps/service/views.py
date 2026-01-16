


from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.http import Http404, HttpResponse, JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.views.generic.list import ListView
from pyquery import PyQuery as pq

from apps.external_api.factory import ApiFactory
from apps.external_api.views import PhormigaTableView
from apps.programmes.models import (
    Course,
    Occurrence,
    Programme,
    ProgrammeOccurrence,
    Semester,
    Year,
)
from apps.programmes.views import PhormigaCreationsProgrammes
from apps.structure.models import Department, Institution
from apps.teachers.models import Teacher
from apps.teachers.views import PhormigaCreationsTeachers

from .models import Assignment, ServiceRequest


class RedirectToServiceRequest(View):
    def get(self, request, *args, **kwargs):
        occurrence = Occurrence.objects.get(id=self.kwargs.get("occurrence"))
        service_request = ServiceRequest.objects.filter(occurrence=occurrence).first()
        if not service_request:
            raise Http404("No service request for this occurrence")
        return redirect(
            "assignment-list",
            service=service_request.id,
        )
    
class RedirectLastService(View):
    def get(self, request, *args, **kwargs):
        year = Year.objects.order_by('-year').first()
        if not year:
            return redirect("years")
        return redirect(
            "year-view",
            year=year.year,
        )

class ServiceRequestView(View):
    def post(self, request, service, *args, **kwargs):
        service_request = get_object_or_404(ServiceRequest, id=service)
        for hours_field in ['t_hours', 'p_hours', 'o_hours']:
            new_value = request.POST.get(hours_field)
            if new_value:
                setattr(service_request, hours_field, new_value)
                service_request.save()
                response = HttpResponse()
                response['HX-Refresh'] = 'true'
                messages.success(request, "Requested hours updated successfully.")
                return response
        for classes_field in ['t_classes', 'p_classes', 'o_classes']:
            new_value = request.POST.get(classes_field)
            if new_value:
                setattr(service_request, classes_field, new_value)
                service_request.save()
                response = HttpResponse()
                response['Request-Success'] = "Class number updated successfully."
                return response
        for classes_hours_field in ['t_classes_hours', 'p_classes_hours', 'o_classes_hours']:
            new_value = request.POST.get(classes_hours_field)
            if new_value:
                setattr(service_request, classes_hours_field, new_value)
                service_request.save()
                response = HttpResponse()
                response['Request-Success'] = "Per class hours updated successfully."
                return response
        
    def delete(self, request, service, *args, **kwargs):
        service_request = get_object_or_404(ServiceRequest, id=service)
        service_request.delete()
        response = HttpResponse()
        response['HX-Refresh'] = 'true'
        return response
    
class AssignmentListView(PhormigaTableView):
    model = Assignment
    api = ApiFactory().phormiga()

    def get_service_request(self):
        service_request = self.kwargs.get("service")
        service_request = get_object_or_404(ServiceRequest, id=service_request)
        return service_request

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context["service_request"] = self.get_service_request()
        context["teachers"] = Teacher.objects.all()
        return context

    def get_queryset(self):
        service = self.get_service_request()
        queryset = super().get_queryset()
        queryset = queryset.filter(service=service)
        return queryset

    def get_options(self, query):
        phormiga = self.api.search_teachers(query)
        return [{"value": teacher["id"], "name": teacher["name"]} for teacher in phormiga]
    
    def fill_form(self, request, phormiga_id):
        teacher = PhormigaCreationsTeachers.create_teacher(self.api, phormiga_id)
        teachers = Teacher.objects.all()
        return render(request, "service/fill_form_assignment.html", 
                      {"teachers": teachers, "teacher": teacher.id})
    
    def create_element(self, request, phormiga_id):
        teacher = Teacher.objects.get(id=request.POST.get("teacher"))
        t_hours = request.POST.get("t_hours") or 0
        p_hours = request.POST.get("p_hours") or 0
        o_hours = request.POST.get("o_hours") or 0
        Assignment.objects.update_or_create(
            service=self.get_service_request(),
            teacher=teacher,
            defaults={
                "t_hours": t_hours,
                "p_hours": p_hours,
                "o_hours": o_hours,
            },
        )

class OccurrenceAssignmentView(View):
    def post(self, request, service, *args, **kwargs):
        teacher = Teacher.objects.get(id=request.POST.get("teacher"))
        t_hours = request.POST.get("t_hours") or 0
        p_hours = request.POST.get("p_hours") or 0
        o_hours = request.POST.get("o_hours") or 0
        service_request = get_object_or_404(ServiceRequest, id=service)
        Assignment.objects.update_or_create(
            service=service_request,
            teacher=teacher,
            defaults={
                "t_hours": t_hours,
                "p_hours": p_hours,
                "o_hours": o_hours,
            },
        )
        return redirect("assignment-list", service)

class AssignmentView(View):
    def post(self, request, assignment, *args, **kwargs):
        t_hours = request.POST.get('t_hours')
        p_hours = request.POST.get('p_hours')
        o_hours = request.POST.get('o_hours')
        assignment = get_object_or_404(Assignment, id=assignment)
        if (t_hours):
            assignment.t_hours = t_hours
        if (p_hours):
            assignment.p_hours = p_hours
        if (o_hours):
            assignment.o_hours = o_hours
        assignment.save()
        response = HttpResponse()
        response['HX-Refresh'] = 'true'
        messages.success(request, "Assigned hours updated successfully.")
        return response
    
    def delete(self, request, assignment, *args, **kwargs):
        service_request = get_object_or_404(Assignment, id=assignment)
        service_request.delete()
        response = HttpResponse()
        response['HX-Refresh'] = 'true'
        return response

class RedirectYearView(View):
    def get(self, request, *args, **kwargs):
        if (request.GET.get("year")):
            try:
                year = (Year.objects.get(year=request.GET.get("year")))
                semester = request.GET.get("semester")
                try:
                    semester = Semester.objects.get(year=year, semester=semester)
                    params = {'semester': semester.semester}
                    url = reverse('year-view', kwargs={'year': year.year}) 
                    query_string = urlencode(params)
                    return redirect(f'{url}?{query_string}')
                except Semester.DoesNotExist:
                    return redirect("year-view", year=year.year)
            except Year.DoesNotExist:
                raise Http404("No year found")
        raise Http404("No year specified")

class YearView(PhormigaTableView):
    model = ServiceRequest
    template_name = 'service/year.html'
    api = ApiFactory().phormiga()

    def get_year(self, **kwargs):
        return self.kwargs.get("year")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        year = Year.objects.get(year=self.get_year())
        context['programmes'] = Programme.objects.all()
        context['occurrences'] = Occurrence.objects.filter(semester__year=year)
        context['departments'] = Department.objects.all()
        context["semesters"] = Semester.objects.filter(year=year)
        context['year'] =  year
        context['semester'] = self.request.GET.get('semester')
        context['URL_PREFIX'] = settings.URL_PREFIX
        return context

    def get_queryset(self):
        queryset = super().get_queryset()
        year = Year.objects.get(year=self.get_year())
        queryset = queryset.filter(occurrence__semester__year=year)
        if (self.request.GET.get('semester')):
            semester = Semester.objects.get(year=year, semester=self.request.GET.get('semester'))
            queryset = queryset.filter(occurrence__semester=semester)
        newqueryset = []
        for service in queryset:
            programme_occurrences = ProgrammeOccurrence.objects.filter(occurrence=service.occurrence)
            newqueryset.append({
                'service': service,
                'programmes': [pc.programme for pc in programme_occurrences]
            })
        return newqueryset
    
    def get_options(self, query):
        year = Year.objects.get(year=self.get_year())
        phormiga_occurs = []
        db_semesters = [semester.semester for semester in year.semesters.all()]
        all_semesters = list(dict.fromkeys(db_semesters + ["1", "2", "A"])) #fixed list because semester might not exist
        for semester in all_semesters:
            phormiga_occurs += self.api.search_occurrence_semester(year.year, semester, query)
        unique_occurs = {occ["id"]: occ for occ in phormiga_occurs}.values()
        return [{"value": occurrence["id"], "name": f'{occurrence["course"]["code"]} {occurrence["course"]["name"]}  {(str(occurrence["semester"]) + "S") if occurrence["semester"] else "A"}'} for occurrence in unique_occurs]
    
    def fill_form(self, request, phormiga_id):
        year = Year.objects.get(year=self.get_year())
        occurrence = PhormigaCreationsProgrammes.create_occurrence(self.api, request, phormiga_id)
        occurrences = Occurrence.objects.filter(semester__year=year)
        departments = Department.objects.all()
        return render(request, "service/fill_form_year.html", 
                      {"occurrences": occurrences, "departments": departments, "occurrence": occurrence.id})  
      
    def create_element(self, request, phormiga_id):        
        year = Year.objects.get(year=self.get_year())
        uploaded_file = request.FILES.get('service')
        if uploaded_file:
            content = uploaded_file.read().decode("ISO-8859-1")
            request.session["uploaded_file"] = content
            request.session.modified = True
            return JsonResponse({"status": "ok"})
        else:
            if request.POST.get('all'):
                occurrences = Occurrence.objects.filter(semester__year=year)
                requested_to = Department.objects.filter(acronym="DEI").first()
                for occurrence in occurrences:
                    ServiceRequest.objects.update_or_create(
                    occurrence=occurrence,
                    requested_to=requested_to,
                    defaults={
                        "t_hours": 0,
                        "p_hours": 0,
                        "o_hours": 0,
                        "t_classes": 0,
                        "p_classes": 0,
                        "o_classes": 0,
                    },
                )
            else:
                occurrence = Occurrence.objects.get(id=request.POST.get("occurrence"))
                requested_to = Department.objects.get(id=request.POST.get("requested_to"))
                ServiceRequest.objects.update_or_create(
                    occurrence=occurrence,
                    requested_to=requested_to,
                    defaults={
                        "t_hours": request.POST.get("t_hours"),
                        "p_hours": request.POST.get("p_hours"),
                        "o_hours": request.POST.get("o_hours"),
                        "t_classes": request.POST.get('t_classes'),
                        "p_classes": request.POST.get('p_classes'),
                        "o_classes": request.POST.get('o_classes'),
                    },
                )
        return redirect(request.path)


class YearSSEView(View):
    api = ApiFactory().phormiga()
    def get(self, request, year):
        file_content = request.session.get("uploaded_file")
        if not file_content:
            return HttpResponse("No file uploaded", status=400)

        content = pq(file_content)
        rows = content("tr.d")
        total = len(rows)

        def event_stream():
            rowspan_spanned = 0
            semester = ""
            yield f"data: {{\"status\": \"start\", \"total\": {total}}}\n\n"
            for i, row in enumerate(rows.items(), start=1):
                try:
                    acronym = row('.t')[0].text
                    rowspan_td = row('td[rowspan]')
                    if rowspan_spanned > 0:
                        rowspan_spanned -= 1
                    elif rowspan_td:
                        rowspan_value = int(rowspan_td.attr('rowspan'))
                        semester = rowspan_td[0].text
                        semester = semester[:-1] if semester.endswith("S") else semester
                        rowspan_spanned = rowspan_value - 1

                    t_hours = float(row('.n')[18].text.replace(',', '.')) + float(row('.n')[23].text.replace(',', '.'))
                    p_hours = float(row('.n')[19].text.replace(',', '.')) + float(row('.n')[20].text.replace(',', '.')) + float(row('.n')[22].text.replace(',', '.'))
                    o_hours = float(row('.n')[21].text.replace(',', '.')) + float(row('.n')[25].text.replace(',', '.'))
                    t_classes = float(row('.n')[9].text.replace(',', '.')) + float(row('.n')[14].text.replace(',', '.'))
                    p_classes = float(row('.n')[10].text.replace(',', '.')) + float(row('.n')[11].text.replace(',', '.')) + float(row('.n')[13].text.replace(',', '.'))
                    o_classes = float(row('.n')[12].text.replace(',', '.')) + float(row('.n')[16].text.replace(',', '.'))
                    t_classes_hours = float(row('.n')[0].text.replace(',', '.')) + float(row('.n')[5].text.replace(',', '.'))
                    p_classes_hours = float(row('.n')[1].text.replace(',', '.')) + float(row('.n')[2].text.replace(',', '.')) + float(row('.n')[4].text.replace(',', '.'))
                    o_classes_hours = float(row('.n')[3].text.replace(',', '.')) + float(row('.n')[7].text.replace(',', '.'))

                    occurrence = self.api.with_limit(1).search_occurrence_semester(year, semester, acronym)
                    if not occurrence:
                        yield f"data: {{\"status\": \"error\", \"message\": \"Occurrence not found for {year}, {semester}, {acronym}\"}}\n\n"
                        continue

                    occurrence = occurrence[0]
                    course = occurrence["course"]
                    course, _ = Course.objects.update_or_create(
                        phormiga_id=course["id"],
                        defaults={
                            "name": course["name"],
                            "acronym": course["acronym"],
                            "code": course["code"],
                        },
                    )
                    department = occurrence["unit"]
                    institution = self.api.get_institution(department["institution_id"])
                    institution, _ = Institution.objects.update_or_create(
                        phormiga_id=institution["id"],
                        defaults={"acronym": institution["acronym"]},
                    )
                    department, _ = Department.objects.update_or_create(
                        sigarra=department["sigarra"],
                        defaults={
                            "phormiga_id": department["id"],
                            "name": department["name"],
                            "acronym": department["acronym"],
                            "institution": institution,
                        },
                    )
                    semester_obj, _ = Semester.objects.update_or_create(year=Year.objects.get(year=year), semester=semester)
                    subarea = course.occurrences.order_by("-semester__year__year", "semester__semester").first().subarea
                    occurrence, _ = Occurrence.objects.update_or_create(
                        sigarra=occurrence["sigarra"],
                        defaults={
                            "phormiga_id": occurrence["id"],
                            "semester": semester_obj,
                            "course": course,
                            "department": department,
                            "subarea": subarea
                        },
                    )
                    requested_to = Department.objects.filter(acronym="DEI").first()
                    ServiceRequest.objects.update_or_create(
                        occurrence=occurrence,
                        requested_to=requested_to,
                        defaults={
                            "t_hours": t_hours,
                            "p_hours": p_hours,
                            "o_hours": o_hours,
                            "t_classes": t_classes,
                            "p_classes": p_classes,
                            "o_classes": o_classes,
                            "t_classes_hours": t_classes_hours,
                            "p_classes_hours": p_classes_hours,
                            "o_classes_hours": o_classes_hours,
                        },
                    )
                    yield f"data: {{\"status\": \"progress\", \"current\": {i}, \"total\": {total}}}\n\n"
                    for edition in self.api.get_occurrence_editions(occurrence.phormiga_id)["items"]:
                        try:
                            programme_data = self.api.get_programme(
                                (self.api.get_plan(edition["edition"]["plan"]["id"]))["programme"]["id"]
                            )
                            programme, _ = Programme.objects.update_or_create(
                                sigarra=programme_data["sigarra"],
                                defaults={
                                    "phormiga_id": programme_data["id"],
                                    "name": programme_data["name"],
                                    "acronym": programme_data["acronym"]
                                },
                            )
                            ProgrammeOccurrence.objects.update_or_create(
                                occurrence=occurrence,
                                programme=programme
                            )
                        except Exception as e:
                            yield f"data: {{\"status\": \"error\", \"message\": \"Programme edition error for {acronym}: {e}\"}}\n\n"

                except Exception as e:
                    yield f"data: {{\"status\": \"error\", \"message\": \"Error processing {year}, {semester}, {acronym if 'acronym' in locals() else 'unknown'}: {e}\"}}\n\n"
            yield "data: {\"status\": \"finished\"}\n\n"

        response = StreamingHttpResponse(event_stream(), content_type="text/event-stream")
        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"
        return response
    
class GeneralView(View):
    def get(self, request, *args, **kwargs):
        year = Year.objects.get(year=self.kwargs.get("year"))
        services = ServiceRequest.objects.filter(occurrence__semester__year=year).select_related(
            'occurrence'
        ).prefetch_related('assignments__teacher')
        semester_data = {}

        for service in services:
            semester = service.occurrence.semester
            occurrence = service.occurrence

            if semester not in semester_data:
                semester_data[semester] = {}
            if occurrence not in semester_data[semester]:
                semester_data[semester][occurrence] = []

            full_hours = service.t_hours + service.p_hours + service.o_hours
            given_hours = 0
            assignment_data = []
            for assignment in service.assignments.all():
                total = assignment.t_hours + assignment.p_hours + assignment.o_hours
                given_hours += total
                percent = (total / full_hours * 100) if full_hours else 0
                assignment_data.append({
                    'teacher': assignment.teacher,
                    'total': total,
                    'percent': round(percent, 1),
                })

            semester_data[semester][occurrence].append({
                'requested_to': service.requested_to.acronym,
                't_hours': service.t_hours,
                'p_hours': service.p_hours,
                'o_hours': service.o_hours,
                'assignments': assignment_data,
                'missing_hours': full_hours- given_hours,
                'given_hours': given_hours,
            })

        return render(request, 'service/service_distribution.html', {
            'year': year,
            'semester_data': semester_data,
        })
    
class OccurrencServiceListView(ListView):
    model = ServiceRequest
    template_name = 'service/occurrence_services_list.html' 
    api = ApiFactory().phormiga()
    def get_occurrence(self, course_code, year_int, semester_str):
        try:
            course = Course.objects.get(code=course_code)
            year = Year.objects.get(year=year_int)
            semester = Semester.objects.get(year=year, semester=semester_str)
            occurrence = Occurrence.objects.get(course=course, semester=semester)
            return occurrence
        except (Course.DoesNotExist, Year.DoesNotExist, Semester.DoesNotExist, Occurrence.DoesNotExist):
            raise Http404("Occurrence does not exist!")
        
    def get(self, request, *args, **kwargs):
        if "query" in request.GET:
            return self.render_options(request, request.GET["query"])
        elif "phormiga" in request.GET:
            return self.fill_form(request, request.GET["phormiga"])
        return super().get(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        occurrence = self.get_occurrence(self.kwargs.get("course"), self.kwargs.get("year"), self.kwargs.get("semester"))
        context['programmes'] = Programme.objects.filter(programmeoccurrence__occurrence=occurrence)
        context['departments'] = Department.objects.all()
        context['occurrence'] = occurrence
        context["teachers"] = Teacher.objects.all()
        service_requests = ServiceRequest.objects.filter(occurrence=occurrence)
        context['assigned_t_hours'] = sum([sr.assigned_t_hours for sr in service_requests])
        context['assigned_p_hours'] = sum([sr.assigned_p_hours for sr in service_requests])
        context['assigned_o_hours'] = sum([sr.assigned_o_hours for sr in service_requests])
        context['missing_t_hours'] = sum([sr.missing_t_hours for sr in service_requests])
        context['missing_p_hours'] = sum([sr.missing_p_hours for sr in service_requests])
        context['missing_o_hours'] = sum([sr.missing_o_hours for sr in service_requests])
        return context

    def get_queryset(self):
        queryset = super().get_queryset()
        occurrence = self.get_occurrence(self.kwargs.get("course"), self.kwargs.get("year"), self.kwargs.get("semester"))
        queryset = queryset.filter(occurrence=occurrence)
        return queryset
    
    def post(self, request, *args, **kwargs):
        if (request.POST.get('service')):
            service = get_object_or_404(ServiceRequest, id=request.POST.get('service'))
            teacher = Teacher.objects.get(id=request.POST.get("teacher"))
            t_hours = request.POST.get("t_hours") or 0
            p_hours = request.POST.get("p_hours") or 0
            o_hours = request.POST.get("o_hours") or 0
            Assignment.objects.update_or_create(
                        service=service,
                        teacher=teacher,
                        defaults={
                            "t_hours": t_hours,
                            "p_hours": p_hours,
                            "o_hours": o_hours,
                        },
                    )            
            messages.success(request, "Assignment created successfully.")
            return redirect(request.path)
        elif request.POST.get('requested_to'):
            occurrence = self.get_occurrence(self.kwargs.get("course"), self.kwargs.get("year"), self.kwargs.get("semester"))
            requested_to = Department.objects.get(id=request.POST.get("requested_to"))
            t_hours = request.POST.get("t_hours", None)
            p_hours = request.POST.get("p_hours", None)
            o_hours = request.POST.get("o_hours", None)
            t_classes = request.POST.get('t_classes')
            p_classes = request.POST.get('p_classes')
            o_classes = request.POST.get('o_classes')
            ServiceRequest.objects.update_or_create(
                occurrence=occurrence,
                requested_to=requested_to,
                defaults={
                    "t_hours": t_hours,
                    "p_hours": p_hours,
                    "o_hours": o_hours,
                    "t_classes": t_classes,
                    "p_classes": p_classes,
                    "o_classes": o_classes,
                },
            )
            return redirect(request.path)
    
    def get_options(self, query):
        phormiga = self.api.search_teachers(query)
        return [{"value": teacher["id"], "name": teacher["name"]} for teacher in phormiga]
    
    def render_options(self, request, query):
        options = self.get_options(query) if query else None
        return render(request, "external_api/phormiga_options.html", {"options": options})

    def fill_form(self, request, phormiga_id):
        teacher = PhormigaCreationsTeachers.create_teacher(self.api, phormiga_id)
        teachers = Teacher.objects.all()
        return render(request, "service/fill_form_assignment.html", 
                      {"teachers": teachers, "teacher": teacher.id, "name": teacher.name})

class RedirectToLastDepServiceView(View):
    def get(self, request, *args, **kwargs):
        department = self.kwargs.get("department")
        year = (Year.objects.get(year=request.GET.get("year"))) if request.GET.get("year") else None
        semester = request.GET.get("semester")
        if not year and not semester:
            semester = Semester.objects.first()
            if not semester:
                raise Http404("No semesters")
        else:
            try:
                semester = Semester.objects.get(year=year, semester=semester)
            except Semester.DoesNotExist:
                semester = Semester.objects.filter(year=year).first()
        return redirect(
            "department-service-list",
            department = department,
            year=semester.year.year,
            semester=semester.semester
        )


class DepartmentServiceListView(PhormigaTableView):
    model = ServiceRequest
    template_name = 'service/department_services_list.html' 
    api = ApiFactory().phormiga()

    def get_department(self):
        department = self.kwargs.get("department")
        department = Department.objects.get(acronym=department)

        if department is None:
            raise Http404("Course does not exist!")

        return department
    
    def get_semester(self):
        semester = self.kwargs.get("semester")
        year = self.kwargs.get("year")
        year = Year.objects.get(year=year)
        semester = Semester.objects.get(semester=semester, year=year)
        if semester is None:
            raise Http404("Semester does not exist!")
        return semester

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        semester = self.get_semester()
        context['programmes'] = Programme.objects.all()
        context['occurrences'] = Occurrence.objects.filter(semester=semester)
        context['department'] = self.get_department()
        context['year'] =  semester.year
        context["years"] = Year.objects.order_by('year')
        context["semesters"] = Semester.objects.filter(year=self.get_semester().year)
        context["semester"] = self.get_semester()
        return context

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(requested_to=self.get_department(),occurrence__semester=self.get_semester())
        newqueryset = []
        for service in queryset:
            programme_occurrences = ProgrammeOccurrence.objects.filter(occurrence=service.occurrence)
            newqueryset.append({
                'service': service,
                'programmes': [pc.programme for pc in programme_occurrences]
            })
        return newqueryset
    
    def get_options(self, query):
        semester = self.get_semester()
        phormiga_occurs = self.api.search_occurrence_semester(semester.year.year, semester.semester, query)
        return [{"value": occurrence["id"], "name": f'{occurrence["course"]["code"]} {occurrence["course"]["name"]}  {(str(occurrence["semester"]) + "S") if occurrence["semester"] else "A"}'} for occurrence in phormiga_occurs]
    
    def fill_form(self, request, phormiga_id):
        occurrence = PhormigaCreationsProgrammes.create_occurrence(self.api, request, phormiga_id)
        occurrences = Occurrence.objects.filter(semester=self.get_semester())
        return render(request, "service/fill_form_department.html", 
                      {"occurrences": occurrences, "occurrence": occurrence.id})  
      
    def create_element(self, request, phormiga_id):        
        occurrence = Occurrence.objects.get(id=request.POST.get("occurrence"))
        requested_to = self.get_department()
        ServiceRequest.objects.update_or_create(
            occurrence=occurrence,
            requested_to=requested_to,
            defaults={
                "t_hours": request.POST.get("t_hours"),
                "p_hours": request.POST.get("p_hours"),
                "o_hours": request.POST.get("o_hours"),
                "t_classes": request.POST.get('t_classes'),
                "p_classes": request.POST.get('p_classes'),
                "o_classes": request.POST.get('o_classes'),
            },
        )
        return redirect(request.path)