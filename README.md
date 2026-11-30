# AAPDC / Banklytics

Offline-first Ethiopian banking statistics, review and analytics portal.

## Current status

The connected React application is available in [`frontend/`](./frontend). It includes:

- React, Vite and strict TypeScript;
- Material UI application shell and design system;
- JWT authentication with automatic refresh-token rotation;
- multi-role navigation and protected routes;
- connected bank, data-entry, review, analytics, reporting, and administration modules;
- a typed API client using the backend's consistent response envelope;
- tests, linting, production builds and route-level code splitting.

See [`frontend/README.md`](./frontend/README.md) for local setup.

The FastAPI foundation is available in [`backend/`](./backend). It includes:

- async SQLAlchemy with PostgreSQL and Alembic migrations;
- local JWT authentication with rotating refresh tokens and login lockout;
- fixed role-based authorization for Admin, Data Entry, Reviewer, Analyst and Viewer;
- admin user lifecycle, role assignment and password reset APIs;
- bank and bank-profile management with audit logs;
- extensible metric, unit and currency catalogs seeded from the specification;
- source-tracked, decimal-safe yearly values with explicit E.C./G.C. periods;
- draft, review, rejection and versioned approval workflows;
- historical branch statistics and bank infrastructure records;
- consistent API envelopes, validation errors, request IDs and health checks;
- SQLite-backed integration tests and optional Redis support.
- idempotent DOCX staging/import with review flags, source traceability and JSON artifacts.

Follow [`backend/README.md`](./backend/README.md) to run PostgreSQL and the API directly, then
start the frontend with `npm run dev`. API documentation is at `http://localhost:8000/docs`.
Change all development credentials before any shared or production deployment.

## Shared-server deployment

Run `./deploy.sh` to deploy the portal to Hostinger VPS `187.77.86.146` at
`http://187.77.86.146/aapdc/`. The script uses the
existing Hostinger SSH key and the dedicated `aapdc-hostinger` Nginx site. The
portal uses its isolated Python 3.12 runtime at `/opt/aapdc/bin/python3`. The API is
available through Nginx at `/aapdc/api/v1`; its internal loopback port is not public. The first
deployment copies the local company database, while later deployments preserve the server
database and uploaded media. Use `./deploy.sh --status` or `./deploy.sh --logs` to inspect the
isolated `aapdc-api` service. To intentionally replace the server database with a verified local
snapshot, run `./deploy.sh --restore-local-data`; the previous server database is backed up first.

Credentials, databases, uploaded files, and imported report artifacts stay outside Git.

The product requirements are in [`banking_statistical_ml_portal_spec.md`](./banking_statistical_ml_portal_spec.md). Source DOCX reports must pass through staging and review before records are marked verified.
