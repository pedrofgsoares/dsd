from django import template
from django.db.models import ExpressionWrapper, F, FloatField, Sum
from django.db.models.functions import Round

from apps.service.models import Assignment
from apps.teachers.models import ExpectedHours

register = template.Library()

@register.simple_tag
def get_expected_hours(teacher, semester):
    return teacher.get_expected(semester)

@register.simple_tag
def get_total_expected(teacher, year):
    return ExpectedHours.objects.filter(
        teacher=teacher,
        semester__year=year  
    ).aggregate(total=Sum('expected'))['total'] or 0

@register.simple_tag
def get_assigned_hours(teacher, semester):
     return Assignment.objects.filter(
        teacher=teacher,
        service__occurrence__semester=semester  
    ).aggregate(total=Round(Sum(ExpressionWrapper(F('t_hours') + F('p_hours') + F('o_hours'), output_field=FloatField())), precision=2))['total'] or 0

@register.simple_tag
def get_total_assigned(teacher, year):
    return Assignment.objects.filter(
        teacher=teacher,
        service__occurrence__semester__year=year  
    ).aggregate(total=Round(Sum(ExpressionWrapper(F('t_hours') + F('p_hours') + F('o_hours'), output_field=FloatField())), precision=2))['total'] or 0

@register.simple_tag
def get_countable_hours(teacher, semester):
    assignments =  Assignment.objects.filter(teacher=teacher, service__occurrence__semester=semester)
    return round(sum(assignment.countable_hours for assignment in assignments),2)

@register.simple_tag
def get_total_countable(teacher, year):
    assignments =  Assignment.objects.filter(teacher=teacher, service__occurrence__semester__year=year)
    return round(sum(assignment.countable_hours for assignment in assignments),2)
