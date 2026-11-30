# Database migrations

Apply all schema changes with `alembic upgrade head`. Create future migrations with
`alembic revision --autogenerate -m "description"` and review the generated operations before
committing them.
