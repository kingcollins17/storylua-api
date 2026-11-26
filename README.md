# storylua-api

Feature-first FastAPI boilerplate with SQLModel, `asyncpg`, and JWT authentication (`PyJWT` + `pwdlib[argon2]`).

## Project Structure

```text
storylua-api/
├── .env.example
├── pyproject.toml
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── database.py
│   │   └── security.py
│   └── features/
│       ├── auth/
│       ├── health/
│       └── users/
└── tests/
    └── test_app.py
```

## Getting Started

1. Activate the virtual environment:

```bash
source .venv/bin/activate
```

2. Configure environment variables:

```bash
cp .env.example .env
```

3. Run the development server:

```bash
fastapi dev app/main.py
```

4. Run tests:

```bash
pytest
```

