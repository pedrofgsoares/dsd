cp db.sqlite3 db.sqlite3.bak

docker compose build

docker compose run --rm dsd poetry run python manage.py migrate
docker compose run --rm dsd poetry run python manage.py collectstatic --noinput --clear

docker compose up -d
