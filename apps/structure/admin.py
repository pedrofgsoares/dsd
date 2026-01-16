from django.contrib import admin

from .models import Department, Institution

admin.site.register(Institution)
admin.site.register(Department)