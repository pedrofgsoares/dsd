from django.contrib import admin

from .models import Course, Occurrence, Programme, Semester

admin.site.register(Programme)
admin.site.register(Course)
admin.site.register(Occurrence)
admin.site.register(Semester)