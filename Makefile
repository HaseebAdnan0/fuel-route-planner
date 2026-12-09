.PHONY: install setup run lint lint-fix tests

install:
	pip install -r requirements-dev.txt

setup:
	python manage.py migrate
	python manage.py load_stations

run:
	python manage.py runserver

lint:
	black --check .
	isort --check-only .
	flake8 .
	mypy .
	pylint --fail-under=9.99 config routing

lint-fix:
	black .
	isort .
	flake8 .
	mypy .
	pylint --fail-under=9.99 config routing

tests:
	pytest --cov=routing --cov-report=term-missing
