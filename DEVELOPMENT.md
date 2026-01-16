Steps used to create the project: 

1. Install petry if not installed

```bash
curl -sSL https://install.python-poetry.org | python3 -
```

2. Init project

``` bash
poetry init 
poetry add django django-crispy-forms
poetry run django-admin startproject config .  # config folder will have base settings, templates and static files
poetry run python manage.py startapp structure # app for departments, areas, ... 
poetry run python manage.py startapp teachers  # app for teachers, ... 
poetry run python manage.py startapp courses   # app for programmes, courses, ocorrences, etc, ...
```

Create a .gitignore, we are going to ignore migrations for now:

```
.env

/static
/staticroot

db.sqlite3
db.sqlite3-journal

__pycache__
.vscode/launch.json

**/**/migrations/__pycache__
**/**/migrations/0*.py
```

**Extra**` add ruff for linting:

```bash
poetry add --group dev ruff
```

And configure it in ```pyproject.toml```.

3. Move teachers and courses folder to a new apps folder

```bash
mkdir apps
mv structure apps
mv teachers apps
mv courses apps
```

In the `apps/structure/apps.py` file, change name to `apps.structure`. Do the same for the `teachers`, and `courses` app.

4. Add apps to project

In `config/settings.py`:

```python
INSTALLED_APPS = [
    "apps.structure",
    "apps.teachers",
    "apps.courses",
    ...
]
```

5. Add crispy_forms, bootstrap and base templates:

In `config/settings.py`:


```python
INSTALLED_APPS = [
    ...,
    "crispy_forms",
]
```

Use bootstrap 5 for forms:

```python
CRISPY_TEMPLATE_PACK = "bootstrap5"
```

Allow base templates in config/templates

```python
import os
...
TEMPLATES = {
    ...,
    "DIRS": [os.path.join(BASE_DIR, "config/templates")],
    ...,
}
```

6. Create base templates:

Create files `config/templates/base.html` and `config/templates/navbar.html`.


7. Create structure model:

Started by creating some base models that have timestamps, uuid as primary keys, and sigarra attributes in `config/models.py`.

Created simple `Institution` and `Department` models in `apps/structure/models.py`.


8. Create a view that lists departments:

In `apps/structure/views.py`, create the `DepartmentListView`:

```python
class DepartmentListView(ListView):
    model = Department
```

9. Create the lists departments template:

In `apps/structure/templates/structure`, create the `list_departments.html` template

10. Configure the routes:

In `config/urls.py` add the apps urls:

```python
urlpatterns = [
    path("admin/", admin.site.urls),
    path("structure/", include("apps.structure.urls")),
    path("teachers/", include("apps.teachers.urls")),
    path("courses/", include("apps.courses.urls")),
]
```

And the corresponding `apps/structure/urls.py`:

```python
from django.urls import path
from .views import DepartmentListView

urlpatterns = [
    path("departments/", DepartmentListView.as_view(), name="department-list"),
]
```

Also add `urls.py` with an empty urlpatterns for the other two apps.

11. Create fixtures so we can add some testing data:

In `apps/structure/fixtures/institutions.json` and `apps/structure/fixtures/departments.json`

12. Create migrations, migrate and load data:

```bash
poetry run python manage.py makemigrations
poetry run python manage.py migrate
poetry run python manage.py loaddata institutions.json
poetry run python manage.py loaddata departments.json
```

12. Test the thing:

```bash
poetry run python manage.py runserver
```

Go to `http://127.0.0.1:8000/structure/departments/`