from django.contrib import messages
from django.db import IntegrityError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import View

from apps.external_api.factory import ApiFactory
from apps.external_api.views import PhormigaTableView

from .models import Department, Institution


class PhormigaCreationsStructure:
    def create_institution(api, phormiga_id):
        institution = api.get_institution(phormiga_id)
        institution, _ = Institution.objects.update_or_create(
            acronym=institution["acronym"],
            defaults={"phormiga_id": institution["id"]}
        )
        return institution
    def create_department(api, phormiga_id):
        department = api.get_department(phormiga_id)
        institution = PhormigaCreationsStructure.create_institution(api, department["institution_id"])
        # Has same sigarra id
        department_obj = Department.objects.filter(sigarra=department["sigarra"]).first()
        if department_obj:
            department_obj.phormiga_id = phormiga_id
            department_obj.name = department["name"]
            department_obj.acronym = department["acronym"]
            department_obj.institution = institution
            department_obj.save()
        else:
            # Has same phormiga id
            department_obj = Department.objects.filter(phormiga_id=phormiga_id).first()
            if department_obj:
                department_obj.sigarra = department["sigarra"]
                department_obj.name = department["name"]
                department_obj.acronym = department["acronym"]
                department_obj.institution = institution
                department_obj.save()
                return department_obj
            else:
                # Has same acronym
                department_obj = Department.objects.filter(acronym=department["acronym"]).first()
                if department_obj:
                    department_obj.sigarra = department["sigarra"]
                    department_obj.phormiga_id = phormiga_id
                    department_obj.name = department["name"]
                    department_obj.institution = institution
                    department_obj.save()
                else:
                    department_obj = Department.objects.create(
                        sigarra=department["sigarra"],
                        phormiga_id=phormiga_id,
                        name=department["name"],
                        acronym=department["acronym"],
                        institution=institution
                    )
        return department_obj

class DepartmentListView(PhormigaTableView):
    model = Department
    api = ApiFactory().phormiga()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["institutions"] = Institution.objects.all()
        return context
    
    def get_options(self, query):
        departments = self.api.search_departments(query)
        return [ {"value": department["id"], "name": department["name"]} for department in departments]
    
    def fill_form(self, request, phormiga_id):
        department = self.api.get_department(phormiga_id)
        institution = self.api.get_institution(department["institution_id"])
        PhormigaCreationsStructure.create_institution(self.api, department["institution_id"])
        institutions= Institution.objects.all()
        return render(request, "structure/fill_form_department.html", 
                      {"name": department["name"], "acronym": department["acronym"], "sigarra": department["sigarra"], 
                       "institution": institution["acronym"], "institutions": institutions, "phormiga_id": phormiga_id})
    
    def create_element(self, request, phormiga_id):
        institution = Institution.objects.get(pk=request.POST.get("institution"))
        try:
            Department.objects.create(
                sigarra=request.POST.get("sigarra") or None,
                phormiga_id=phormiga_id,
                name=request.POST.get("name"),
                acronym=request.POST.get("acronym"),
                institution=institution
            )
        except IntegrityError:
            messages.error(request, "A department with the same data already exists.")
            return redirect(request.META.get("HTTP_REFERER", "/"))

class InstitutionListView(PhormigaTableView):
    model = Institution
    api = ApiFactory().phormiga()

    def fill_form(self, request, phormiga_id):
        institution = self.api.get_institution(phormiga_id)
        return render(request, "structure/fill_form_institution.html", 
                      {"acronym": institution["acronym"], "phormiga_id": phormiga_id})

    def get_options(self, query):
        institutions = self.api.with_limit(5).search_institutions(query)
        return [{"value": institution["id"], "name": institution["acronym"]} for institution in institutions]

    def create_element(self, request, phormiga_id):
        Institution.objects.update_or_create(
            acronym=request.POST.get("acronym").lower(),
            defaults={
                "name": request.POST.get("name"),
                "phormiga_id": phormiga_id
            }
        )

class InstitutionView(View):
    def delete(self, request, institution, *args, **kwargs):
        inst = get_object_or_404(Institution, id=institution)
        inst.delete()
        response = HttpResponse()
        response['HX-Refresh'] = 'true'
        return response
    def post(self, request, institution, *args, **kwargs):
        institution = get_object_or_404(Institution, id=institution)
        acronym = request.POST.get('acronym')
        name = request.POST.get('name')
        institution.acronym = acronym
        institution.name = name
        institution.save()
        return redirect(request.META.get('HTTP_REFERER', '/'))
    
class DepartmentView(View):
    def delete(self, request, department, *args, **kwargs):
        dep = get_object_or_404(Department, id=department)
        dep.delete()
        response = HttpResponse()
        response['HX-Refresh'] = 'true'
        return response
    
    def post(self, request, department, *args, **kwargs):
        department = get_object_or_404(Department, id=department)
        department.name = request.POST.get('name')
        department.acronym = request.POST.get('acronym')

        institution_id = request.POST.get('institution')
        if institution_id:
            department.institution_id = institution_id
        
        department.sigarra = request.POST.get('sigarra') or None

        department.save()
        return redirect(request.META.get('HTTP_REFERER', '/'))
    
