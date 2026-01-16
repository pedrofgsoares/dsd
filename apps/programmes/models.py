from django.db import models

from apps.structure.models import Department
from config.models import BaseModel, MaybeSigarraModel, PhormigaModel


class Year(BaseModel):
    year = models.IntegerField(unique=True)

    def __str__(self):
        return f"{self.year}/{str(self.year + 1)[-2:]}"
    
    class Meta:
        ordering = ['-year']

class Semester(BaseModel):
    year = models.ForeignKey(Year, on_delete=models.CASCADE, related_name='semesters')
    semester = models.CharField(max_length=1)

    def __str__(self) -> str:
        semester_display = f"{self.semester}S" if self.semester.isdigit() else self.semester
        return f"{self.year} {semester_display}"    
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["year", "semester"],
                name="unique_semester",
            )
        ]
        ordering = ["-year__year", "semester"]


class Programme(MaybeSigarraModel):
    name = models.CharField(max_length=256)
    acronym = models.CharField(max_length=16)
    type = models.CharField(max_length=32, null=True)

    def __str__(self) -> str:
        return self.name
    
    class Meta:
        ordering = ['acronym']


class Course(PhormigaModel):
    name = models.CharField(max_length=256)
    acronym = models.CharField(max_length=16)
    code = models.CharField(max_length=16, unique=True)

    def __str__(self) -> str:
        return self.name
    
    class Meta:
        ordering = ['code']
    
class Subarea(BaseModel):
    name = models.CharField(max_length=64)
    code = models.CharField(max_length=16, unique=True)

class Occurrence(MaybeSigarraModel):
    semester = models.ForeignKey(Semester, related_name="occurrences",on_delete=models.CASCADE)
    course = models.ForeignKey(Course, related_name="occurrences", on_delete=models.CASCADE)
    department = models.ForeignKey(Department, related_name="occurrences", on_delete=models.CASCADE)
    subarea = models.ForeignKey(Subarea, on_delete=models.CASCADE, null=True)

    observations =  models.CharField(max_length=600,null=True)

    t_factor = models.FloatField(default=1)
    p_factor = models.FloatField(default=1)
    o_factor = models.FloatField(default=1)

    def __str__(self) -> str:
        return f"{self.course.code} - {self.course.acronym} ({self.semester})"
    
    class Meta:
        ordering = ["-semester__year__year", "semester__semester", "course__code"]
        constraints = [
            models.UniqueConstraint(
                fields=["semester", "course"],
                name="unique_semester_course",
            )
        ]
    
class ProgrammeOccurrence(BaseModel):
    programme = models.ForeignKey(Programme, on_delete=models.CASCADE)
    occurrence = models.ForeignKey(Occurrence, on_delete=models.CASCADE, related_name='programme_occurrences')
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["programme", "occurrence"],
                name="unique_programme_ocurrence",
            )
        ]
