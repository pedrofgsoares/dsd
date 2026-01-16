from django.db import models
from django.db.models import CASCADE, TextChoices
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.programmes.models import Semester, Year
from apps.structure.models import Department
from config.models import MaybeSigarraModel, TimestampedModel


class Position(TextChoices):
    TEACHER = 'Teacher'
    FELLOW = 'Fellow'
    RESEARCHER = 'Researcher'
    ADMINISTRATIVE = 'Administrative'
    OTHER = "Other"

class State(TextChoices):
    ACTIVE = 'Active'
    NOTACTIVE = 'Not Active'
    RETIRED = 'Retired'
    OTHER = "Other"

class Teacher(MaybeSigarraModel):
    name = models.CharField(max_length=256)
    email = models.CharField(max_length=256, null=True)
    acronym = models.CharField(max_length=16, null=True)
    category = models.CharField(max_length=256, null=True)
    position = models.CharField(
        max_length=16,
        choices=Position.choices,
        default=Position.TEACHER, null=True
    )
    state = models.CharField(max_length=16, 
                             choices=State.choices,
                             null=True)
    department = models.ForeignKey(Department, on_delete=CASCADE, null=True, related_name="teachers")
    observations =  models.CharField(max_length=600,null=True)
    found_on = models.CharField(max_length=16, null=True)

    class Meta:
        ordering = ["name"]
        
    def get_expected(self, semester):
        expected = ExpectedHours.objects.filter(teacher=self, semester=semester)
        if expected:
            return (expected.first().expected or 0)
        return 0

    def __str__(self) -> str:
        return self.name


class ExpectedHours(TimestampedModel):
    teacher = models.ForeignKey(Teacher, on_delete=CASCADE, related_name="expected_hours")
    semester = models.ForeignKey(Semester, on_delete=CASCADE)
    expected = models.IntegerField(null=True)

    def save(self, *args, **kwargs):
        if not self.expected and self.semester.semester != "A":
            self.expected = self.expected_by_category(self.teacher.category) 
        super().save(*args, **kwargs)

    def expected_by_category(self, category):
        if (category == "Professor Catedrático"):
            return 5
        elif (category == "Professor Auxiliar"):
            return 8
        elif (category == "Professor Associado"):
            return 7
        else:
            return None

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['teacher', 'semester'], name='unique_teacher_semester')
        ]

@receiver(post_save, sender=Teacher)
def create_assignment_for_service_request(sender, instance, created, **kwargs):
    if created: 
        years = Year.objects.all()
        for year in years:
            for semester in year.semesters.all():
                ExpectedHours.objects.create(
                    teacher=instance,
                    semester=semester
                )

@receiver(post_save, sender=Semester)
def create_expected_hours_for_semester(sender, instance, created, **kwargs):
    if created:
        for teacher in Teacher.objects.all():
            ExpectedHours.objects.get_or_create(
                teacher=teacher,
                semester=instance
            )