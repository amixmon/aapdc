# Banklytics frontend

React application for the Banking Statistical Analytics & Machine Learning Portal. Every
feature module is connected to the FastAPI backend under `/api/v1`.

## Run locally

```bash
npm install
npm run dev
```

The development server runs at `http://localhost:5173` and proxies `/api` to
`http://127.0.0.1:8000`. Start the backend first. To use another API host, copy
`.env.example` to `.env` and change `VITE_API_BASE_URL`.

## Authentication

Sign-in uses the backend's JWT access and rotating refresh tokens. The browser stores the
current session, automatically refreshes an expired access token, and clears invalid sessions.
Use the initial administrator configured in `backend/.env`, then create active staff users from
Administration → Users.

## Connected modules

- Dashboard summaries and recent statistics
- Bank profiles, compressed WebP logos, branch history, and infrastructure
- Source-backed yearly data entry and submission
- Review, approval, and rejection workflow
- Analytics, bank comparison, data quality, and CSV reports
- User, role, catalog, and audit administration

## Architecture

```text
src/
├── app/               application composition, routing and navigation
├── config/            environment configuration
├── features/          domain-oriented feature modules
│   ├── admin/         user and role management
│   ├── auth/          session, guards and authentication service
│   ├── banks/         bank, branch and infrastructure operations
│   ├── statistics/    entry, review and data-quality workflows
│   ├── analytics/     verified-data exploration and comparison
│   └── reports/       traceable exports
├── layouts/           authenticated application shell
├── shared/            reusable UI, API and generic pages
├── styles/            global styles
├── test/              test environment setup
└── theme/             Material UI design system
```

Broad role-based authorization is enforced twice: navigation items are filtered for usability,
and protected route branches enforce access independently. The backend remains the security
authority. Stable role identifiers are ready for permission policies later without changing the
session or user foundation.

## Quality commands

```bash
npm run typecheck
npm run lint
npm run test
npm run build
```
