from django.contrib import admin

from .models import Assignment, ServiceRequest

admin.site.register(ServiceRequest)
admin.site.register(Assignment)