from django.db import models
from django.db.models import CASCADE, Sum

from apps.programmes.models import Occurrence
from apps.structure.models import Department
from apps.teachers.models import Teacher
from config.models import TimestampedModel


class ServiceRequest(TimestampedModel):
    requested_to = models.ForeignKey(Department, on_delete=CASCADE, related_name="service_provided")

    occurrence = models.ForeignKey(Occurrence, related_name="service_requests", on_delete=CASCADE)

    t_hours = models.FloatField() 
    p_hours = models.FloatField() 
    o_hours = models.FloatField() 
    
    t_classes = models.IntegerField() 
    p_classes = models.IntegerField() 
    o_classes = models.IntegerField() 

    t_classes_hours = models.FloatField(default=0) 
    p_classes_hours = models.FloatField(default=0) 
    o_classes_hours = models.FloatField(default=0) 

    @property
    def assigned_t_hours(self):
        return round(self.assignments.aggregate(Sum('t_hours'))['t_hours__sum'] or float(0), 2)

    @property
    def assigned_p_hours(self):
        return round(self.assignments.aggregate(Sum('p_hours'))['p_hours__sum'] or float(0),2)

    @property
    def assigned_o_hours(self):
        return round(self.assignments.aggregate(Sum('o_hours'))['o_hours__sum'] or float(0),2)

    @property
    def missing_t_hours(self):
        return round(float(self.t_hours) - self.assigned_t_hours,2)

    @property
    def missing_p_hours(self):
        return round(float(self.p_hours) - self.assigned_p_hours,2)
    
    @property
    def missing_o_hours(self):
        return round(float(self.o_hours) - self.assigned_o_hours,2)

    def __str__(self) -> str:
        return f"{self.occurrence} (T-{self.t_hours}h/P-{self.p_hours}h)"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["occurrence", "requested_to"],
                name="unique_occurrence_requested_to",
            )
        ]
        ordering = ["occurrence__course__code"] 

class Assignment(TimestampedModel):
    service = models.ForeignKey(ServiceRequest, related_name="assignments", on_delete=CASCADE)
    teacher = models.ForeignKey(Teacher, related_name="assignments", on_delete=CASCADE)
    t_hours = models.FloatField() 
    p_hours = models.FloatField()
    o_hours = models.FloatField()
    @property
    def countable_hours(self):
        return self.p_hours * self.service.occurrence.p_factor + self.t_hours * self.service.occurrence.t_factor + self.o_hours * self.service.occurrence.o_factor
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["service", "teacher"],
                name="unique_service_teacher",
            )
        ]
        ordering = ["teacher__name"] 