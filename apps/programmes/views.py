from urllib.parse import parse_qs

from django.contrib import messages
from django.db import IntegrityError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import ListView, TemplateView, View

from apps.external_api.factory import ApiFactory
from apps.external_api.views import PhormigaTableView
from apps.service.models import Assignment, ServiceRequest
from apps.structure.models import Department
from apps.structure.views import PhormigaCreationsStructure

from .models import Course, Occurrence, Programme, ProgrammeOccurrence, Semester, Subarea, Year


class PhormigaCreationsProgrammes:
    def create_programme(api, phormiga_id):
        programme = api.get_programme(phormiga_id)
        # Has same sigarra id
        programme_obj = Programme.objects.filter(sigarra=programme["sigarra"]).first()
        if programme_obj:
            programme_obj.phormiga_id = phormiga_id
            programme_obj.name = programme["name"]
            programme_obj.acronym = programme["acronym"]
            programme_obj.type = programme["type"]
            programme_obj.save()
        else:
            # Has same phormiga id
            programme_obj = Programme.objects.filter(phormiga_id=phormiga_id).first()
            if programme_obj:
                programme_obj.sigarra = programme["sigarra"]
                programme_obj.name = programme["name"]
                programme_obj.acronym = programme["acronym"]
                programme_obj.type = programme["type"]
                programme_obj.save()
            else:
                programme_obj = Programme.objects.create(
                    sigarra=programme["sigarra"],
                    phormiga_id=phormiga_id,
                    name=programme["name"],
                    acronym=programme["acronym"],
                    type=programme["type"]
                )
        return programme_obj
    def create_course(api, phormiga_id):
        course = api.get_course(phormiga_id)
        # Has same code
        course_obj = Course.objects.filter(code=course["code"]).first()
        if course_obj:
            course_obj.phormiga_id = phormiga_id
            course_obj.name = course["name"]
            course_obj.acronym = course["acronym"]
            course_obj.save()
        else:
            # Has same phormiga id
            course_obj = Course.objects.filter(phormiga_id=phormiga_id).first()
            if course_obj:
                course_obj.code = course["code"]
                course_obj.name = course["name"]
                course_obj.acronym = course["acronym"]
                course_obj.save()
            else:
                course_obj = Course.objects.create(code=course["code"], phormiga_id=phormiga_id,
                                                 name=course["name"], acronym=course["acronym"])
        return course_obj
    def create_occurrence(api, request, phormiga_id):
        occurrence = api.get_occurrence(phormiga_id)
        year, _ = Year.objects.get_or_create(year=int(occurrence["year"]))
        semester, _ = Semester.objects.get_or_create(
            year = year,
            semester=occurrence["semester"] or "A"
        )
        department = PhormigaCreationsStructure.create_department(api, occurrence["unit"]["id"])
        course = PhormigaCreationsProgrammes.create_course(api, occurrence["course"]["id"])
        subarea = course.occurrences.order_by("-semester__year__year", "semester__semester").first().subarea
        occurrence_obj, created = Occurrence.objects.update_or_create(
            semester=semester,
            course=course,
            defaults={
                "phormiga_id": phormiga_id,
                "sigarra": occurrence["sigarra"],
                "t_factor": request.POST.get("t_factor") or 1,
                "p_factor": request.POST.get("p_factor") or 1,
                "o_factor": request.POST.get("o_factor") or 1,
                "department": department,
                "subarea": subarea,
            },
        )
        for edition in api.get_occurrence_editions(occurrence_obj.id)["items"]:
            programme = PhormigaCreationsProgrammes.create_programme(api, (api.get_plan(edition["edition"]["plan"]["id"]))["programme"]["id"])
            ProgrammeOccurrence.objects.update_or_create(
                occurrence=occurrence_obj, 
                defaults={"programme": programme}
            )
        return occurrence_obj

class ProgrammeListView(PhormigaTableView):
    model = Programme
    api = ApiFactory().phormiga()

    def fill_form(self, request, phormiga_id):
        programme = self.api.get_programme(phormiga_id)
        return render(request, "programmes/fill_form_programme.html", 
                      {"name": programme["name"], "acronym": programme["acronym"], "sigarra": programme["sigarra"], "type": programme["type"],"phormiga_id": phormiga_id})

    def get_options(self, query):
        programmes = self.api.search_programmes(query)
        return [{"value": programme["id"], "name": programme["name"]} for programme in programmes]

    def create_element(self, request, phormiga_id):
        try:
            Programme.objects.create(
                sigarra=request.POST.get("sigarra") or None,
                phormiga_id=phormiga_id,
                name=request.POST.get("name"),
                acronym=request.POST.get("acronym"),
                type=request.POST.get("type")
            )
        except IntegrityError:
            messages.error(request, "A programme with that data already exists.")
            return redirect(request.META.get("HTTP_REFERER", "/"))

class ProgrammeView(View):
    def delete(self, request, programme, *args, **kwargs):
        prog = get_object_or_404(Programme, id=programme)
        prog.delete()
        response = HttpResponse()
        response['HX-Refresh'] = 'true'
        return response
    def post(self, request, programme, *args, **kwargs):
        programme = get_object_or_404(Programme, id=programme)
        programme.name = request.POST.get('name')
        programme.acronym = request.POST.get('acronym')
        programme.sigarra = request.POST.get('sigarra') or None
        programme.save()
        return redirect(request.META.get('HTTP_REFERER', '/'))


class CourseListView(PhormigaTableView):
    model = Course
    api = ApiFactory().phormiga()

    def fill_form(self, request, phormiga_id):
        course = self.api.get_course(phormiga_id)
        return render(request, "programmes/fill_form_course.html", 
                      {"name": course["name"], "acronym": course["acronym"], "code": course["code"], "phormiga_id": phormiga_id})
    
    def get_options(self, query):
        courses = self.api.search_courses(query)
        return [{"value": course["id"], "name": course["code"] + " " + course["name"]} for course in courses]
    
    def create_element(self, request, phormiga_id):
        Course.objects.update_or_create(
            code=request.POST.get("code"),
            defaults={"phormiga_id": phormiga_id, "name":request.POST.get("name"), "acronym":request.POST.get("acronym")}
        )

class CourseView(View):
    def delete(self, request, course, *args, **kwargs):
        course = get_object_or_404(Course, id=course)
        course.delete()
        response = HttpResponse()
        response['HX-Refresh'] = 'true'
        return response
    def post(self, request, course, *args, **kwargs):
        course = get_object_or_404(Course, id=course)
        course.name = request.POST.get('name')
        course.acronym = request.POST.get('acronym')
        course.code = request.POST.get('code')
        course.save()
        return redirect(request.META.get('HTTP_REFERER', '/'))

class RedirectToLastDepOccurrenceView(View):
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
            "department-occurrence-list",
            department = department,
            year=semester.year.year,
            semester=semester.semester
        )

class OccurrenceDepartmentListView(PhormigaTableView):
    model = Occurrence
    api = ApiFactory().phormiga()
    template_name = 'programmes/occurrence_list_department.html'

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
        context["courses"] = Course.objects.all()
        context["programmes"] = Programme.objects.all()
        context["subareas"] = Subarea.objects.all()
        context["department"] = self.get_department()
        context["years"] = Year.objects.order_by('year')
        context["semesters"] = Semester.objects.filter(year=self.get_semester().year)
        context["semester"] = self.get_semester()
        return context

    def get_queryset(self):
        department = self.get_department()
        semester = self.get_semester()
        queryset = super().get_queryset()
        queryset = queryset.filter(
            department=department, semester=semester
        )
        for occurrence in queryset:
            programmes = Programme.objects.filter(
                programmeoccurrence__occurrence=occurrence
            ).distinct()
            occurrence.selected_programmes = list(programmes)
        return queryset
    
    def fill_form(self, request, phormiga_id):
        occurrence = self.api.get_occurrence(phormiga_id)
        programmes = []
        for edition in self.api.get_occurrence_editions(occurrence["id"])["items"]:
            programme = PhormigaCreationsProgrammes.create_programme(self.api, (self.api.get_plan(edition["edition"]["plan"]["id"]))["programme"]["id"])
            programmes.append(programme.acronym)
        course = PhormigaCreationsProgrammes.create_course(self.api, occurrence["course"]["id"])
        allProgrammes = Programme.objects.all()
        subareas = Subarea.objects.all()
        courses = Course.objects.all()
        return render(request, "programmes/fill_form_dep_occurrence.html", 
                      {"sigarra": occurrence["sigarra"], "programmes": programmes, "allProgrammes": allProgrammes, "course": course, "courses": courses,
                       "subareas": subareas, "phormiga_id": phormiga_id, "previous_occurrence": course.occurrences.order_by("-semester__year__year", "semester__semester").first()})
    
    def get_options(self, query):
        semester = self.get_semester()
        occurrences = self.api.search_occurrence_semester(semester.year.year, semester.semester, query)
        return [{"value": occurrence["id"], "name": f'{occurrence["course"]["code"]} {occurrence["course"]["name"]}  {(str(occurrence["semester"]) + "S") if occurrence["semester"] else "A"}'} for occurrence in occurrences]
    
    def create_element(self, request, phormiga_id):
        department = self.get_department()
        semester = self.get_semester()
        course = Course.objects.get(id=request.POST.get("course"))
        if request.POST.get("subarea"):
            subarea = Subarea.objects.get(id=request.POST.get("subarea"))
        else: 
            subarea = None
        try:
            occurrence = Occurrence.objects.create(
                sigarra=request.POST.get("sigarra") or None,
                phormiga_id=phormiga_id,
                t_factor=request.POST.get("t_factor"), 
                p_factor=request.POST.get("p_factor"), 
                o_factor=request.POST.get("o_factor"),
                semester=semester,
                department=department,
                subarea=subarea,
                course=course
            )
            programmes = request.POST.getlist('programmes')
            for programme in programmes:
                if programme:
                    prog = Programme.objects.get(id=programme)
                    ProgrammeOccurrence.objects.update_or_create(
                        occurrence=occurrence, programme=prog)
        except IntegrityError:
            messages.error(request, "An occurrence with the same data already exists.")
            return redirect(request.META.get("HTTP_REFERER", "/"))
        
class OccurrenceListView(PhormigaTableView):
    model = Occurrence
    api = ApiFactory().phormiga()

    def get_course(self):
        course = self.kwargs.get("course")
        course = Course.objects.get(code=course)

        if course is None:
            raise Http404("Course does not exist!")

        return course
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["departments"] = Department.objects.all()
        context["programmes"] = Programme.objects.all()
        context["subareas"] = Subarea.objects.all()
        context["course"] = self.get_course()
        context["previous_occurrence"] =  self.get_course().occurrences.order_by("-semester__year__year", "semester__semester").first()
        return context

    def get_queryset(self):
        course = self.get_course()
        queryset = super().get_queryset()
        queryset = queryset.filter(
            course=course
        )
        for occurrence in queryset:
            programmes = Programme.objects.filter(
                programmeoccurrence__occurrence=occurrence
            ).distinct()
            occurrence.selected_programmes = list(programmes)
        return queryset
    
    def fill_form(self, request, phormiga_id):
        occurrence = self.api.get_occurrence(phormiga_id)
        programmes = []
        for edition in self.api.get_occurrence_editions(occurrence["id"])["items"]:
            programme = PhormigaCreationsProgrammes.create_programme(self.api, (self.api.get_plan(edition["edition"]["plan"]["id"]))["programme"]["id"])
            programmes.append(programme.acronym)
        PhormigaCreationsStructure.create_department(self.api, occurrence["unit"]["id"])
        PhormigaCreationsProgrammes.create_course(self.api, occurrence["course"]["id"])
        departments = Department.objects.all()
        allProgrammes = Programme.objects.all()
        subareas = Subarea.objects.all()
        semester = occurrence['semester'] if occurrence['semester'] else "A"
        return render(request, "programmes/fill_form_occurrence.html", 
                      {"year": occurrence["year"], "semester": semester, "sigarra": occurrence["sigarra"], 
                       "department": occurrence["unit"]["acronym"], "programmes": programmes, "departments": departments, "allProgrammes": allProgrammes,
                       "subareas": subareas, "phormiga_id": phormiga_id, "previous_occurrence": self.get_course().occurrences.order_by("-semester__year__year", "semester__semester").first()})
    
    def get_options(self, query):
        course = self.get_course()
        phormiga = course.phormiga_id
        if not phormiga:
            search = self.api.with_limit(1).search_courses(course.code)
            if search:
                phormiga = search[0]["id"]
        occurrences = self.api.get_occurrences_course_year(phormiga, query)
        return [{"value": occurrence["id"], "name": f"{occurrence["course"]["name"]} {occurrence["year"]} {(str(occurrence["semester"]) + "S") if occurrence["semester"] else "A"}"} for occurrence in occurrences] 
    
    def create_element(self, request, phormiga_id):
        course = self.get_course()
        year, _ = Year.objects.get_or_create(year=int(request.POST.get("year")))
        semester, _ = Semester.objects.get_or_create(
            year = year,
            semester=request.POST.get("semester")
        )
        department = Department.objects.get(id=request.POST.get("department"))
        if request.POST.get("subarea"):
            subarea = Subarea.objects.get(id=request.POST.get("subarea"))
        else: 
            subarea = None
        try:
            occurrence = Occurrence.objects.create(
                sigarra=request.POST.get("sigarra") or None,
                phormiga_id=phormiga_id,
                t_factor=request.POST.get("t_factor"), 
                p_factor=request.POST.get("p_factor"), 
                o_factor=request.POST.get("o_factor"),
                semester=semester,
                department=department,
                subarea=subarea,
                course=course
            )
            programmes = request.POST.getlist('programmes')
            for programme in programmes:
                if programme:
                    prog = Programme.objects.get(id=programme)
                    ProgrammeOccurrence.objects.update_or_create(
                        occurrence=occurrence, programme=prog)
        except IntegrityError:
            messages.error(request, "An occurrence with the same data already exists.")
            return redirect(request.META.get("HTTP_REFERER", "/"))
        

class OccurrenceView(View):
    def put(self, request, occurrence, *args, **kwargs):
        data = parse_qs(request.body.decode('utf-8'), keep_blank_values=True)
        occur = get_object_or_404(Occurrence, id=occurrence)
        t_factor = data.get('t_factor')
        response = HttpResponse()
        if t_factor: 
            occur.t_factor = float(t_factor[0])
            response['Request-Success'] = "Factor updated successfully."
        p_factor = data.get('p_factor')
        if p_factor: 
            occur.p_factor = float(p_factor[0])
            response['Request-Success'] = "Factor updated successfully."
        o_factor = data.get('o_factor')
        if o_factor: 
            occur.o_factor = float(o_factor[0])
            response['Request-Success'] = "Factor updated successfully."
        observation = data.get('observation')
        if observation:
            occur.observations = observation[0]
            response['HX-Refresh'] = 'true'
        occur.save()
        return response
    def post(elf, request, occurrence, *args, **kwargs):
        if request.POST.get("subarea"):
            subarea = Subarea.objects.get(id=request.POST.get("subarea"))
        else: 
            subarea = None
        occurrence = get_object_or_404(Occurrence, id=occurrence)
        occurrence.department = Department.objects.get(id=request.POST.get("department"))
        occurrence.subarea = subarea
        occurrence.t_factor = request.POST.get("t_factor")
        occurrence.p_factor = request.POST.get("p_factor")
        occurrence.o_factor = request.POST.get("o_factor")
        occurrence.sigarra = request.POST.get("sigarra") or None
        occurrence.save()
        ProgrammeOccurrence.objects.filter(occurrence=occurrence).delete()
        programmes = request.POST.getlist('programmes')
        for programme in programmes:
            if programme:
                prog = Programme.objects.get(id=programme)
                ProgrammeOccurrence.objects.update_or_create(
                    occurrence=occurrence, programme=prog)
        return redirect(request.META.get('HTTP_REFERER', '/'))
    def delete(self, request, occurrence, *args, **kwargs):
        occurrence = get_object_or_404(Occurrence, id=occurrence)
        occurrence.delete()
        response = HttpResponse()
        response['HX-Refresh'] = 'true'
        return response

class RedirectToLastProgrammeOccurrenceView(View):
    def get(self, request, *args, **kwargs):
        year = request.GET.get("year")
        if not year:
            year = Year.objects.order_by("year").reverse().first()
            if not year:
                raise Http404("No editions")
        else:
            year = Year.objects.get(year=year)

        return redirect(
            "programme-occurrence-list",
            programme=self.kwargs.get("programme"),
            year=year.year,
        )

class ProgrammeOccurrenceListView(ListView):
    model = ProgrammeOccurrence
    def get_programme(self):
        programme = self.kwargs.get("programme")
        programme = Programme.objects.filter(acronym=programme).first()

        if programme is None:
            raise Http404("Programme does not exist!")

        return programme
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["programme"] = self.get_programme()
        context["year"] = self.kwargs.get("year")
        return context
    
    def get_queryset(self):
        programme=self.get_programme()
        queryset = super().get_queryset()
        year = Year.objects.get(year=self.kwargs.get("year"))
        queryset = queryset.filter(
            programme=programme, occurrence__semester__year=year
        )
        return queryset

class YearsView(TemplateView):
    template_name = 'programmes/years.html'
    api = ApiFactory().phormiga()

    def post(self, request, *args, **kwargs):
        year_value = request.POST.get("year")

        new_year, _ = Year.objects.get_or_create(year=year_value)

        semester = request.POST.get("semester")
        if semester:
            try:
                Semester.objects.create(year=new_year, semester=semester)
            except IntegrityError:
                messages.error(request, f"Semester {semester} for year {new_year} already exists.")
            return redirect(request.path)

        action = request.POST.get("action")
        if action == "create":
            return redirect(request.path)
        
        prev_year = Year.objects.filter(year__lt=new_year.year).order_by("-year").first()

        if prev_year:
            for old_semester in prev_year.semesters.all():
                new_semester = Semester.objects.create(year=new_year, semester=old_semester.semester)

                for occ in old_semester.occurrences.all():
                    try:
                        phormiga_occurrences = self.api.get_occurrences_course_year(occ.course.phormiga_id, new_year.year)

                        matching_occurrence = None
                        for o in phormiga_occurrences:
                            semester_value = o.get("semester")
                            if str(semester_value).strip().replace("S", "") == str(new_semester.semester).strip().replace("S", ""):
                                matching_occurrence = o
                                break

                        if matching_occurrence:
                            new_sigarra = matching_occurrence.get("sigarra")
                            new_phormiga_id = matching_occurrence.get("id")
                        else:
                            new_sigarra = None
                            new_phormiga_id = None
                    except Exception:
                        new_sigarra = None
                        new_phormiga_id = None

                    new_occ = Occurrence.objects.create(
                        sigarra=new_sigarra,
                        phormiga_id=new_phormiga_id,
                        semester=new_semester,
                        course=occ.course,
                        department=occ.department,
                        subarea=occ.subarea
                    )

                    for sr in occ.service_requests.all():
                        new_sr = ServiceRequest.objects.create(
                            requested_to=sr.requested_to,
                            occurrence=new_occ,
                            t_hours=sr.t_hours,
                            p_hours=sr.p_hours,
                            o_hours=sr.o_hours,
                            t_classes=sr.t_classes,
                            p_classes=sr.p_classes,
                            o_classes=sr.o_classes,
                            t_classes_hours=sr.t_classes_hours,
                            p_classes_hours=sr.p_classes_hours,
                            o_classes_hours=sr.o_classes_hours,
                        )
                        for a in sr.assignments.all():
                            Assignment.objects.create(
                                service=new_sr,
                                teacher=a.teacher,
                                t_hours=a.t_hours,
                                p_hours=a.p_hours,
                                o_hours=a.o_hours,
                            )

        return redirect(request.path)

    
class YearView(View):
    def delete(self, request, year, *args, **kwargs):
        year = get_object_or_404(Year, id=year)
        year.delete()
        response = HttpResponse()
        response['HX-Refresh'] = 'true'
        return response
    
class SemesterView(View):
    def delete(self, request, semester, *args, **kwargs):
        semester = get_object_or_404(Semester, id=semester)
        semester.delete()
        response = HttpResponse()
        response['HX-Refresh'] = 'true'
        return response
    
class SubareasView(ListView):
    model = Subarea

class RedirectToLastSubareaOccurrenceView(View):
    def get(self, request, *args, **kwargs):
        year = request.GET.get("year")
        if not year:
            year = Year.objects.order_by("year").reverse().first()
            if not year:
                raise Http404("No editions")
        else:
            year = Year.objects.get(year=year)

        return redirect(
            "subarea-occurrence-list",
            subarea=self.kwargs.get("subarea"),
            year=year.year,
        )

class SubareaOccurrenceListView(ListView):
    model = Occurrence  
    template_name = 'programmes/subarea_occurrence_list.html'

    def get_subarea(self):
        subarea = self.kwargs.get("subarea")
        try:
            subarea = Subarea.objects.get(code=subarea)
        except Subarea.DoesNotExist:
            raise Http404("Subarea does not exist!")
        return subarea

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["subarea"] = self.get_subarea() 
        context["year"] = self.kwargs.get("year")
        return context

    def get_queryset(self):
        subarea = self.get_subarea()
        year = self.kwargs.get("year")

        try:
            year_obj = Year.objects.get(year=year)
        except Year.DoesNotExist:
            raise Http404("Year does not exist!")

        queryset = Occurrence.objects.filter(
            subarea=subarea,
            semester__year=year_obj
        )
        for occurrence in queryset:
            try:
                service = ServiceRequest.objects.filter(occurrence=occurrence).first()
                occurrence.assigned_hours = service.assigned_t_hours + service.assigned_t_hours + service.assigned_o_hours
            except ServiceRequest.DoesNotExist:
                occurrence.assigned_hours = 0
        return queryset

def get_semesters(request):
    year = request.GET.get('year')
    if not year or not year.isdigit():
        return HttpResponse('<datalist id="semesters"></datalist>')
    try:
        year = Year.objects.get(year=int(year)) 
    except Year.DoesNotExist:
        return HttpResponse('<datalist id="semesters"></datalist>')

    semesters = Semester.objects.filter(year=year).values_list('semester', flat=True)

    html = '<datalist id="semesters">'
    for semester in semesters:
        html += f'<option value="{semester}">'
    html += '</datalist>'
    return HttpResponse(html)

