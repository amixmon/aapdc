# Banklytics API

FastAPI backend for the Banklytics banking statistics and analytics portal.

## Local development

1. Copy `.env.example` to `.env` and set a strong `APP_SECRET` and initial admin password.
2. Create the configured PostgreSQL database. Redis is optional and disabled in the local example.
3. Install the project with `python -m pip install -e '.[dev]'`.
4. Apply migrations with `alembic upgrade head`.
5. Seed the fixed roles and initial administrator with `banklytics seed`.
6. Run the API with `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`.

Interactive API documentation is available at `/docs`. All application endpoints are
versioned under `/api/v1`, and application responses use a consistent envelope.

For a zero-service local workspace, the backend also supports SQLite. Set
`DATABASE_URL=sqlite+aiosqlite:///./banklytics.db` and `REDIS_ENABLED=false` in `.env`, then
run the same migration, seed, and server commands. PostgreSQL remains the deployment target.

## Statistical data foundation

The seed command creates the catalog defined by the product specification:

- ETB, thousand/million/billion Birr, count, percentage, ratio, length, and area units;
- Ethiopian Birr as the initial currency;
- the core financial, deposit, lending, customer, tax, rate, and profitability metrics.

Yearly values use explicit Ethiopian or Gregorian reporting periods. Input units are converted
to the metric's canonical unit with decimal arithmetic while the original value and unit remain
traceable. Missing values are stored as `NULL` with `is_missing=true` and a required note.

Statistic workflow:

```text
DRAFT -> NEEDS_REVIEW -> VERIFIED
                      -> REJECTED -> DRAFT
```

Data Entry Officers can manage their own drafts and submit them. Reviewers and Administrators
approve or reject submissions. Verified records cannot be edited; corrections create a new
version, and only one verified version is marked current.

## Architecture

- `app/api`: transport concerns and role guards
- `app/services`: use cases and business rules
- `app/repositories`: database queries
- `app/models`: SQLAlchemy persistence models
- `app/schemas`: Pydantic request and response contracts
- `app/core`: configuration, security, logging, and shared errors
- `migrations`: versioned PostgreSQL schema changes

Bank logos are uploaded through the authenticated bank endpoint as PNG, JPEG, or WebP files.
The server validates the raster image, removes source metadata, limits it to 512×512, and stores
the result as compressed WebP under the configured `MEDIA_ROOT`. The default upload limit is
5 MB; dimensions, quality, and size limits are configurable through the environment.

## DOCX data import

Apply migrations and run the source-specific importer from `backend/`:

```bash
alembic upgrade head
banklytics import-docx "../2018 የባንኮች ስታቲስቲካል ትንተና.docx"
```

The importer is idempotent by SHA-256 checksum. It preserves every extracted record in
`import_batches` and `import_rows`, writes a reviewable JSON artifact to `import_artifacts/`,
normalizes deterministic values into the application tables, and records the operation in the
audit log. Exact duplicate representations are staged but not inserted twice. Questionable
values are imported with `NEEDS_REVIEW` status when a safe metric mapping exists; broken,
conflicting, or unmappable source rows remain in staging. No record is automatically verified.

Bank logos are intentionally excluded from DOCX imports and remain available for manual upload.

## Analytics API

Analytics use only current verified statistic revisions and are calculated server-side:

- `GET /api/v1/analytics/dashboard` returns complete KPI counts, six core industry trends,
  rankings, branch distribution, completeness, and deterministic observations;
- `GET /api/v1/analytics/banks/{bank_id}` returns bank trends, descriptive statistics,
  ratios, correlations, quality, branches, infrastructure, and completeness;
- `GET /api/v1/analytics/compare` compares two to five banks in absolute, growth, indexed,
  or normalized mode.

The calculation functions are isolated in `app/analytics` and do not depend on HTTP or the
database, keeping the descriptive statistics testable and reusable.

Role-based access is enforced in the API and service layers. Permission-level policy can be
added later without changing the user, role, or audit foundations.
