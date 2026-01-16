# DSD

### Overview:
This project enables the distribution of teaching services at DEI at FEUP. The platform facilitates the assignment of teaching classes to the academic staff.

## Installation
Prerequisites
- Python
- Poetry
```bash
curl -sSL https://install.python-poetry.org | python3 -
```

#### Clone the repository:
```bash
git clone https://gitlab.up.pt/dei/dsd.git
```

#### Change to project directory:
```bash
cd dsd
```

#### Install dependencies
```bash
poetry install
```

#### Make migrations:
```bash
poetry run python manage.py makemigrations
poetry run python manage.py migrate
```

#### (optional) Load fixtures data:
```bash
poetry run python manage.py loaddata institutions.json
poetry run python manage.py loaddata departments.json
poetry run python manage.py loaddata programmes.json
poetry run python manage.py loaddata semester.json
```

#### Additional Requirements:

For full functionality of the platform, ensure you are connected to eduroam or the FEUP VPN.

#### Run server:
```bash
poetry run python manage.py runserver
```

Go to http://127.0.0.1:8000/structure/departments/ or other existing URL
