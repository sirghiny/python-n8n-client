DOCKER          := $(if $(shell which podman), podman, docker)
DOCKER_COMPOSE  := $(DOCKER)-compose
PYTHON_VERSION  := 3.12.12
VENV_NAME       := n8n
VENV_PREFIX     := ~/.pyenv/versions/$(VENV_NAME)/bin
PYTHON          := $(VENV_PREFIX)/python
PIP             := $(VENV_PREFIX)/pip
PYTEST          := $(VENV_PREFIX)/pytest
RUFF            := $(VENV_PREFIX)/ruff
MYPY            := $(VENV_PREFIX)/mypy

# N8N Docker Commands #
up:
	$(DOCKER_COMPOSE) up

up-background:
	$(DOCKER_COMPOSE) up -d

down:
	$(DOCKER_COMPOSE) down

restart:
	make down
	make up-background

pyenv:
	@if [ ! -d "$(HOME)/.pyenv/versions/$(VENV_NAME)" ]; then \
		pyenv virtualenv $(PYTHON_VERSION) $(VENV_NAME); \
	fi
	$(MAKE) venv

venv:
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"

test:
	$(PYTEST) tests/ -v --ignore=tests/e2e

e2e:
	@set -a && [ -f .env ] && . ./.env; set +a; $(PYTEST) tests/e2e/ -v -m e2e

test-all:
	make up-background
	make test
	make e2e

lint:
	$(RUFF) check src/ tests/

format:
	$(RUFF) format src/ tests/

format-check:
	$(RUFF) format --check src/ tests/

typecheck:
	$(MYPY) src/

pre-commit:
	( \
       source $(VENV_PREFIX)/activate; \
	   pre-commit run --all-files; \
    )

install:
	$(PIP) install -e ".[dev]"

check-compat:
	$(PYTHON) -m n8n

sync-spec:
	./scripts/sync-n8n-openapi.sh

build:
	$(PYTHON) -m build

version:
	@$(PYTHON) -c "from n8n._version import __version__; print(__version__)"

bump-patch:
	$(VENV_PREFIX)/bump-my-version bump patch

bump-minor:
	$(VENV_PREFIX)/bump-my-version bump minor

bump-major:
	$(VENV_PREFIX)/bump-my-version bump major

check: lint typecheck test-all

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name .coverage -delete 2>/dev/null || true
	find . -type d -name htmlcov -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf dist/ build/

coverage:
	$(PYTEST) tests/ --ignore=tests/e2e --cov=src/n8n --cov-report=term-missing --cov-report=html
	mkdir -p .caches/coverage && mv .coverage .caches/coverage/.coverage

tree:
	tree -I ".gi|.data|.caches|__pycache__|dist|build|*.egg-info|htmlcov|.pytest_cache|.mypy_cache"
