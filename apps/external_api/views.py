from abc import abstractmethod

from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.generic.list import ListView


class PhormigaTableView(ListView):
    @abstractmethod
    def get_options(self, query):
        pass

    @abstractmethod
    def create_element(self, request, phormiga_id):
        pass

    @abstractmethod
    def fill_form(self, request, phormiga_id):
        pass

    def get(self, request, *args, **kwargs):
        if "query" in request.GET:
            return self.render_options(request, request.GET["query"])
        elif "phormiga" in request.GET:
            return self.fill_form(request, request.GET["phormiga"])
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        phormiga_id = request.POST.get("phormiga_id", None) or None
        result = self.create_element(request, phormiga_id)
        if isinstance(result, JsonResponse):
            return result  # already a JSON response
        else:
            return redirect(request.path) 


    def render_options(self, request, query):
        options = self.get_options(query) if query else None
        return render(request, "external_api/phormiga_options.html", {"options": options})
