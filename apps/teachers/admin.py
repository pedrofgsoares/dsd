from django.contrib import admin

from .models import ExpectedHours, Teacher

admin.site.register(Teacher)
admin.site.register(ExpectedHours)