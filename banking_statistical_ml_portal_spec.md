# Banking Statistical Analytics & Machine Learning Portal
## Complete Developer Specification for Codex

> **Project type:** Data Science student final/capstone project  
> **Primary use:** Internal office statistical analysis of Ethiopian banks  
> **Deployment modes:** Fully offline on an office LAN, or online on a VPS/server later  
> **Initial source dataset:** `2018 የባንኮች ስታቲስቲካል ትንተና.docx`  
> **Primary backend language:** Python  
> **Recommended backend framework:** FastAPI  
> **Primary database:** PostgreSQL  
> **Cache / realtime coordination:** Redis  
> **Frontend:** React + Vite + TypeScript + React Router + Material UI  
> **Realtime:** WebSockets  

---

# 1. Project Summary

Build an internal web-based **Banking Statistical Analytics & Machine Learning Portal** that converts the current manual Word-document-based banking statistical analysis workflow into a structured, searchable, validated, visual, and extensible information system.

The current document is not only a narrative report. It contains a mixture of:

- bank profile information;
- yearly financial statistics;
- branch information;
- building/infrastructure information;
- descriptive statistical interpretation;
- trend analysis;
- missing values;
- inconsistent units;
- malformed spreadsheet-derived values.

The application must transform this into a proper data pipeline:

```text
Raw Source Documents / Excel / Manual Entry
                    ↓
            Data Validation
                    ↓
          Data Cleaning / Review
                    ↓
              PostgreSQL
                    ↓
     Statistical Analytics Engine
                    ↓
     Dashboards / Comparison / Reports
                    ↓
       ML / Forecasting / Anomaly Detection
```

The system must work **without internet access** when installed on an office LAN.

---

# 2. Main Objective

The system should allow authorized office staff to:

1. Register and manage banks.
2. Enter yearly banking statistics manually.
3. Import yearly data from Excel/CSV.
4. Validate and review imported values.
5. Keep a history of changes and approvals.
6. Generate descriptive statistical analysis automatically.
7. Compare banks and years.
8. Display interactive dashboards and charts.
9. Detect suspicious or abnormal values.
10. Run basic forecasting where enough historical data exists.
11. Export reports to PDF/Excel/CSV.
12. Operate completely offline.
13. Be deployable online later without rewriting the application.

---

# 3. Initial Dataset

The initial application dataset comes from the supplied DOCX report.

The report covers data collected from **23 banks**, although the original study intended to collect data from 31 financial institutions.

The initial migration process must be:

```text
DOCX
  ↓
Extract tables and structured values
  ↓
Normalize bank names / years / metrics
  ↓
Normalize units
  ↓
Mark missing or questionable values
  ↓
Human review
  ↓
Import into PostgreSQL
```

Do **not** silently fabricate missing values.

A missing value is not the same as zero.

For example:

- `0` means a value is known and is actually zero.
- `NULL` means the value is unavailable / unknown / not reported.
- `N/A` from the source should normally become `NULL` with a note.
- malformed values must be flagged for review.

The source document contains examples of mixed units, spreadsheet scientific notation, duplicated/misnamed variables, `#REF!`, dashes, missing years, and possible label/value mismatches.

Therefore the DOCX is the **initial source dataset**, not a database-ready dataset.

---

# 4. Core Data Categories

## 4.1 Bank Profile

Each bank may have:

- official name in English;
- official name in Amharic;
- short name;
- bank type;
- ownership type;
- year established;
- operational start date;
- headquarters address;
- Addis Ababa sub-city;
- headquarters latitude/longitude if added later;
- website;
- notes;
- active/inactive status.

---

## 4.2 Branch Statistics

Branch data should be stored by bank and year when possible.

Fields:

- Addis Ababa branches;
- regional branches;
- nationwide total branches;
- branch growth;
- source;
- verification status;
- notes.

Never store only the latest branch count if historical branch counts are available.

---

## 4.3 Building / Infrastructure Data

Possible fields:

- headquarters ownership type;
- owned / rented / purchased / under construction;
- building name;
- address;
- construction/purchase cost;
- currency;
- number of floors;
- basement floors;
- height;
- year completed;
- status;
- notes.

This information changes rarely and should be separate from yearly financial statistics.

---

## 4.4 Yearly Financial Statistics

The database must support the following core metrics:

- Total Revenue
- Total Expense
- Profit
- Profit Before Tax
- Profit After Tax
- Net Income
- Total Capital
- Total Assets
- Customer Deposits
- Bank Deposits
- Loans / Outstanding Loans
- Non-Performing Loans (NPL)
- Interest Income
- Interest Rate
- Foreign Exchange / FX Position
- Tax Paid
- Number of Customers
- Earnings Per Share (EPS)
- Any additional metric defined later

Do not hard-code the system so tightly that adding another metric requires a database redesign.

---

# 5. Metric Model

Use a flexible metric catalog.

Recommended concept:

```text
MetricDefinition
----------------
id
code
name_en
name_am
category
value_type
default_unit
currency
is_percentage
is_required
description
active
```

Examples:

```text
TOTAL_REVENUE
TOTAL_EXPENSE
PROFIT_BEFORE_TAX
NET_INCOME
TOTAL_CAPITAL
CUSTOMER_DEPOSITS
BANK_DEPOSITS
INTEREST_INCOME
NPL
FOREIGN_EXCHANGE
TAX_PAID
INTEREST_RATE
TOTAL_ASSETS
CUSTOMER_COUNT
EPS
```

The yearly values should point to a metric definition rather than requiring a new database column for every possible variable.

This makes the portal extensible.

---

# 6. Recommended Technology Stack

## 6.1 Frontend

Use the latest stable versions available at implementation time.

Current baseline:

- React 19.2+
- Vite 8.x
- TypeScript 5.9+
- React Router latest stable
- Material UI latest stable (MUI v9 baseline)
- MUI X where useful
- TanStack Query for API/server state
- React Hook Form for forms
- Zod for client-side validation where useful
- Axios or native Fetch wrapper
- Recharts or Apache ECharts for charts
- date-fns for date formatting
- i18next if multilingual UI is required

### Important clarification

There is currently no TypeScript 8 stable release.

Use **latest stable TypeScript**, currently the TypeScript 5.9 line.

Do not confuse this with Vite 8.

---

## 6.2 Backend

### Selected Framework: FastAPI

FastAPI is the preferred backend framework for this project.

Reasons:

- Python-native;
- ideal for Data Science and ML integration;
- excellent async support;
- native WebSocket support;
- automatic OpenAPI documentation;
- strong Pydantic validation;
- easy integration with PostgreSQL;
- easy integration with Redis;
- clean REST API architecture;
- high performance;
- easy Docker deployment;
- suitable for both offline LAN and online hosting.

Use FastAPI instead of Flask for this project.

Django is also capable, but FastAPI is a cleaner fit because this project is API-first, analytics-heavy, asynchronous, and ML-oriented.

### Backend libraries

Recommended:

- FastAPI
- Uvicorn
- Pydantic v2
- pydantic-settings
- SQLAlchemy 2.x
- Alembic
- asyncpg
- psycopg where needed
- redis-py
- python-jose or PyJWT
- passlib/argon2 or pwdlib
- pandas
- NumPy
- SciPy
- scikit-learn
- statsmodels
- joblib
- openpyxl
- python-multipart
- structlog or standard structured logging
- pytest
- pytest-asyncio
- httpx

---

## 6.3 Database

Primary database:

```text
PostgreSQL
```

Use PostgreSQL for:

- banks;
- users;
- roles;
- yearly metrics;
- source metadata;
- approvals;
- imports;
- audit logs;
- generated analysis;
- model metadata;
- report metadata.

Use proper numeric/decimal database types for financial values.

Do not use floating-point types for money.

Prefer:

```text
NUMERIC(24, 6)
```

or another carefully chosen decimal precision.

---

## 6.4 Redis

Redis should be used for:

- caching frequently requested dashboard aggregates;
- WebSocket coordination;
- Pub/Sub;
- session/token support if needed;
- distributed locks where useful;
- temporary import progress;
- background-job status;
- rate-limiting if needed.

Redis is not the permanent source of truth.

PostgreSQL remains the authoritative database.

---

# 7. Realtime Architecture

Use WebSockets for realtime UI updates.

Examples:

- import progress;
- validation progress;
- data approval notifications;
- dashboard refresh notification;
- report-generation progress;
- ML job progress;
- users being notified when reviewed data changes.

Architecture:

```text
React Client
    ↕ WebSocket
FastAPI
    ↕
Redis Pub/Sub
    ↕
Other FastAPI Worker / Job Worker
```

For a single-server offline installation, this still works.

For future multi-instance deployment, Redis allows WebSocket events to be coordinated between instances.

---

# 8. Offline and Online Deployment

## 8.1 Offline Office LAN

Example:

```text
Office Server
├── Nginx / Caddy
├── React production build
├── FastAPI
├── PostgreSQL
├── Redis
├── background worker
└── local file storage

Office PCs
   ↓
Browser
   ↓
http://192.168.x.x
```

The entire system must work without cloud dependencies.

Do not require:

- Firebase;
- Supabase cloud;
- external authentication providers;
- external AI APIs;
- cloud object storage;
- internet-only services.

Optional online features may be added later, but the core application must remain functional offline.

---

## 8.2 Online Deployment Later

The same Dockerized architecture can later run on:

- VPS;
- government datacenter;
- private cloud;
- DigitalOcean;
- AWS;
- Azure;
- other Linux servers.

Recommended production deployment:

```text
Reverse Proxy
    ↓
React static frontend
    ↓
FastAPI API
    ↓
PostgreSQL
Redis
Worker
```

Use Docker Compose initially.

Kubernetes is unnecessary for the student project.

---

# 9. Data Entry Workflows

The portal must support three primary entry modes.

---

## 9.1 Manual Entry

Workflow:

```text
Banks
  ↓
Select Bank
  ↓
Select / Add Year
  ↓
Enter Statistics
  ↓
Validate
  ↓
Save Draft
  ↓
Submit for Review
  ↓
Approve
```

Example form:

```text
Bank: Bunna Bank
Year: 2017 E.C.

Total Revenue:          11,739,793,000
Total Expense:           9,112,588,000
Profit Before Tax:       2,627,204,000
Total Capital:           9,403,506,426
Customer Deposits:      44,208,172,000
Bank Deposits:          50,969,699,855
Interest Income:         7,911,065,000
NPL:                     1,630,379,385
Foreign Exchange:          195,200,000
Tax Paid:                  669,952,000
Interest Rate:                    7%
```

Each field should support:

- numeric value;
- unit;
- currency;
- source;
- optional note;
- data-quality status.

---

## 9.2 Excel / CSV Import

This should be the preferred bulk workflow.

Provide a downloadable standard import template.

Recommended normalized import format:

```csv
bank_code,year,metric_code,value,unit,currency,source,notes
BUNNA,2017,TOTAL_REVENUE,11739793000,BIRR,ETB,Bunna Bank Annual Report,
BUNNA,2017,TOTAL_EXPENSE,9112588000,BIRR,ETB,Bunna Bank Annual Report,
BUNNA,2017,NPL,1630379385,BIRR,ETB,Bunna Bank Annual Report,
```

This long/normalized format is preferred because new metrics can be introduced without adding spreadsheet columns.

A wide-format template may also be supported for office convenience.

Import process:

```text
Upload Excel / CSV
        ↓
Parse
        ↓
Map bank names
        ↓
Map metrics
        ↓
Normalize values
        ↓
Validate
        ↓
Preview
        ↓
Show errors/warnings
        ↓
User confirms
        ↓
Save as Draft Import
        ↓
Reviewer approves
```

---

## 9.3 Initial DOCX Migration

The supplied DOCX must be treated as a one-time initial migration source.

Do not make office users manually retype all values.

Create an extraction/migration script.

It should:

1. read DOCX paragraphs and tables;
2. identify bank sections;
3. identify years;
4. map Amharic labels to metric codes;
5. normalize numbers;
6. normalize percentage values;
7. normalize units;
8. preserve source text;
9. flag questionable records;
10. generate an intermediate CSV/JSON;
11. allow human verification;
12. seed PostgreSQL only after review.

Never automatically interpret ambiguous source values as correct.

---

# 10. Data Validation

Validation is a core feature, not optional.

Validate:

- bank exists;
- year is valid;
- metric exists;
- numeric format;
- percentage bounds;
- financial value is not accidentally entered as a percentage;
- unit is known;
- currency is valid;
- duplicate bank/year/metric entries;
- suspiciously huge changes;
- missing required values;
- impossible negative values where negatives are not allowed;
- relationship consistency.

Examples of warnings:

```text
WARNING: Revenue increased by 1,400% compared with previous year.

WARNING: Expense is greater than revenue.

WARNING: Interest rate value appears to be a currency amount.

WARNING: Duplicate TOTAL_REVENUE exists for Bank X / 2017.

WARNING: NPL is missing.

ERROR: Value contains spreadsheet error '#REF!'.

ERROR: Unknown bank name.

ERROR: Unknown unit.
```

Do not block every unusual value.

Some unusual values may be valid.

Differentiate:

```text
ERROR
WARNING
INFO
```

---

# 11. Data Quality Status

Each imported/entered value should support a quality status.

Suggested statuses:

```text
DRAFT
VALIDATED
NEEDS_REVIEW
VERIFIED
REJECTED
```

Optional confidence field:

```text
LOW
MEDIUM
HIGH
```

Keep source notes so analysts can trace where a value came from.

---

# 12. Approval Workflow

Recommended roles:

## Admin

Can:

- manage users;
- manage roles;
- manage bank definitions;
- manage metric definitions;
- manage system settings;
- approve/reject if authorized;
- access audit logs.

## Data Entry Officer

Can:

- create bank yearly records;
- import files;
- edit own drafts;
- submit for review.

Cannot silently edit approved historical values.

## Reviewer / Statistician

Can:

- inspect submitted data;
- compare against source;
- approve;
- reject;
- add corrections/comments.

## Analyst

Can:

- view dashboards;
- compare banks;
- run statistical analysis;
- run supported models;
- generate reports.

## Viewer

Read-only.

---

# 13. Audit Trail

Every important data change must be auditable.

Store:

- user;
- timestamp;
- entity;
- action;
- old value;
- new value;
- reason/comment;
- IP address where appropriate;
- source;
- approval status.

Examples:

```text
CREATED_STATISTIC
UPDATED_STATISTIC
SUBMITTED_FOR_REVIEW
APPROVED_STATISTIC
REJECTED_STATISTIC
IMPORTED_FILE
DELETED_DRAFT
GENERATED_REPORT
RAN_MODEL
```

Never permanently destroy approved financial history without explicit administrative handling.

Prefer soft deletion where appropriate.

---

# 14. Statistical Analytics Engine

This project should strongly demonstrate Data Science fundamentals.

Implement descriptive statistical calculations including:

- count;
- mean;
- median;
- minimum;
- maximum;
- standard deviation;
- variance;
- range;
- year-over-year growth;
- CAGR;
- percentage change;
- trend slope;
- profit margin;
- expense-to-income ratio;
- deposit growth;
- capital growth;
- NPL growth;
- NPL-to-loan ratio when denominator data is available;
- branch growth;
- customer growth;
- tax growth;
- correlation between selected metrics where meaningful.

Never calculate a ratio when required source variables are missing.

---

# 15. Automatic Trend Interpretation

The existing source document contains human-written interpretations such as:

- revenue increased;
- expenses increased;
- profit decreased;
- deposits grew;
- NPL increased;
- capital expanded.

The application should generate objective rule-based summaries automatically.

Example:

```text
From 2013 to 2017, total revenue increased by 102.6%.
Revenue followed a positive overall trend.

Expenses increased faster than revenue during the last two observed years.

Profit peaked in 2015 and declined afterward.

NPL decreased until 2016 but increased in 2017.
```

This does not require an LLM.

Use deterministic Python calculations and templates so the system works offline.

---

# 16. Machine Learning Scope

Do not misrepresent the available dataset.

The supplied data commonly contains only approximately 3–5 annual observations per bank.

That is too small for sophisticated machine-learning models.

The initial ML component should therefore be modest and academically defensible.

---

## 16.1 Forecasting

Potential methods:

- Linear Regression
- Ridge Regression
- Polynomial Regression only where justified
- Exponential Smoothing
- Holt's Linear Trend
- ARIMA only if enough observations become available
- other time-series methods later

Do not run a model when the minimum-data requirement is not satisfied.

The UI should clearly state:

```text
Insufficient historical data for reliable forecasting
```

when appropriate.

---

## 16.2 Anomaly Detection

Useful anomaly signals include:

- extreme YoY revenue change;
- extreme expense growth;
- unexpected profit collapse;
- abnormal NPL increase;
- deposit decline;
- capital decline;
- inconsistent ratios;
- input values far outside historical distribution.

Initial anomaly detection may combine:

- deterministic thresholds;
- z-score where data quantity allows;
- IQR;
- Isolation Forest only when enough observations exist.

For this dataset, rule-based and statistical anomaly detection is often more defensible than complex ML.

---

## 16.3 Model Evaluation

Where forecasting is run, expose evaluation metrics when possible:

- MAE;
- RMSE;
- MAPE;
- R² where appropriate.

Do not show fake confidence.

The system must save:

- model type;
- model parameters;
- training range;
- metrics used;
- evaluation values;
- generated date;
- model version.

---

# 17. Dashboard

The landing dashboard should summarize the dataset.

Suggested KPI cards:

```text
Total Banks
Banks with Verified Data
Years Covered
Total Revenue
Total Deposits
Total Capital
Average Profit Growth
Outstanding Validation Warnings
```

Charts may include:

- industry revenue trend;
- industry expense trend;
- profit trend;
- customer deposit trend;
- capital trend;
- NPL trend;
- branch distribution;
- bank ranking;
- Addis Ababa vs regional branch distribution;
- year-over-year growth;
- data completeness.

---

# 18. Bank Detail Page

Route example:

```text
/banks/:bankId
```

Sections:

```text
Overview
Profile
Yearly Statistics
Trends
Ratios
Branches
Infrastructure
Data Quality
Forecasts
Reports
Audit History
```

The user should be able to select:

```text
2013 → 2017
```

and choose metrics to visualize.

---

# 19. Bank Comparison

Route:

```text
/compare
```

Allow multiple banks to be selected.

Comparison metrics:

- revenue;
- expense;
- profit;
- capital;
- deposits;
- NPL;
- branches;
- customers;
- tax;
- growth rates.

Support normalization because banks have very different absolute scales.

Optional view:

```text
Absolute Values
Growth %
Indexed Growth (base year = 100)
```

---

# 20. Reports

Generate reports from verified data.

Report types:

- individual bank report;
- bank comparison report;
- yearly industry report;
- trend analysis report;
- data-quality report;
- ML/forecast report.

Exports:

- PDF;
- Excel;
- CSV.

Reports should include:

- selected period;
- source status;
- charts;
- statistical summary;
- automatic observations;
- missing-data notes;
- generated timestamp.

---

# 21. Authentication and Security

Use secure local authentication.

Recommended:

- username/email + password;
- Argon2 password hashing;
- short-lived access token;
- refresh-token rotation;
- role-based authorization;
- account lockout/rate limiting;
- password reset by administrator for fully offline mode;
- optional 2FA later.

Never store plaintext passwords.

For LAN deployment, still use HTTPS when practical.

---

# 22. API Design

Base path:

```text
/api/v1
```

Suggested endpoints:

```text
/auth/login
/auth/refresh
/auth/logout
/auth/me

/users
/roles

/banks
/banks/{id}
/banks/{id}/profile
/banks/{id}/branches
/banks/{id}/statistics

/metrics
/units

/statistics
/statistics/{id}

/imports
/imports/{id}
/imports/{id}/preview
/imports/{id}/validate
/imports/{id}/confirm

/reviews
/reviews/{id}/approve
/reviews/{id}/reject

/analytics/dashboard
/analytics/banks/{id}
/analytics/compare

/models
/models/run
/models/{id}
/forecasts

/reports
/reports/{id}

/audit-logs

/ws
```

Use pagination for collection endpoints.

Use filtering and sorting.

---

# 23. API Response Convention

Example:

```json
{
  "data": {},
  "meta": {},
  "error": null
}
```

For errors:

```json
{
  "data": null,
  "meta": {},
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "One or more fields are invalid",
    "details": []
  }
}
```

Use appropriate HTTP status codes.

---

# 24. Recommended Database Schema

Core tables:

```text
users
roles
user_roles

banks
bank_profiles
bank_branches
bank_infrastructure

metric_definitions
units
currencies

statistic_values
statistic_sources

imports
import_rows
validation_issues

review_requests
review_comments

analysis_results

ml_models
ml_runs
forecasts
anomalies

reports

audit_logs

system_settings
```

---

# 25. Key Statistic Table Design

Recommended:

```text
statistic_values
----------------
id UUID PK
bank_id UUID FK
year INTEGER
metric_id UUID FK
value NUMERIC
unit_id UUID FK
currency_id UUID FK NULL
source_id UUID FK NULL
status ENUM
quality_confidence ENUM NULL
notes TEXT NULL
created_by UUID
updated_by UUID
created_at TIMESTAMPTZ
updated_at TIMESTAMPTZ
approved_by UUID NULL
approved_at TIMESTAMPTZ NULL
version INTEGER
```

Unique constraint concept:

```text
(bank_id, year, metric_id, version)
```

There should be one current approved value for the same bank/year/metric.

Historical versions must remain available.

---

# 26. Source Tracking

Source table example:

```text
statistic_sources
-----------------
id
source_type
title
organization
document_name
report_year
page_or_section
file_path
notes
created_at
```

Source types:

```text
DOCX
PDF
EXCEL
CSV
ANNUAL_REPORT
MANUAL_ENTRY
OTHER
```

---

# 27. Numeric Normalization

Store canonical monetary values in the smallest practical whole currency unit, normally Birr.

Example:

```text
Input: 15.5 Billion ETB
Stored canonical value: 15,500,000,000
Original value: 15.5
Original unit: BILLION_ETB
```

Keep original representation in import staging data for traceability.

Unit conversion examples:

```text
1 thousand ETB  = 1,000 ETB
1 million ETB   = 1,000,000 ETB
1 billion ETB   = 1,000,000,000 ETB
```

Never mix units in analytics.

---

# 28. Ethiopian and Gregorian Years

The source uses Ethiopian calendar years such as:

```text
2013
2014
2015
2016
2017
```

The UI and database must explicitly identify the calendar system.

Recommended:

```text
year_ec
year_gc_start
year_gc_end
```

or a standardized reporting-period table.

Do not blindly label Ethiopian year 2017 as Gregorian 2017.

The UI should show:

```text
2017 E.C.
```

where appropriate.

---

# 29. Frontend UX

Use Material UI as the main UI system.

Requirements:

- responsive desktop-first admin portal;
- modern Material styling;
- light and dark theme support if desired;
- accessible keyboard navigation;
- clear validation messages;
- dense data tables where appropriate;
- sticky headers;
- filters;
- search;
- sortable tables;
- pagination;
- skeleton loading;
- empty states;
- error states;
- confirmation dialogs only for destructive actions.

Preferred layout:

```text
App Bar
Sidebar
Main Content
```

Primary modules in sidebar:

```text
Dashboard
Banks
Data Entry
Imports
Reviews
Analytics
Compare
Forecasting
Reports
Data Quality
Users
Audit Logs
Settings
```

Visibility depends on role.

---

# 30. Frontend State Strategy

Use:

```text
TanStack Query
```

for server state.

Use React local state/context only for lightweight client state.

Avoid a large Redux store unless a real need appears.

Authentication state can use a focused context/store.

---

# 31. React Router

Use React Router's latest stable data/declarative APIs suitable for a Vite SPA.

Example route structure:

```text
/
├── login
└── app
    ├── dashboard
    ├── banks
    │   ├── index
    │   └── :bankId
    ├── data-entry
    ├── imports
    │   └── :importId
    ├── reviews
    ├── analytics
    ├── compare
    ├── forecasts
    ├── reports
    ├── users
    ├── audit
    └── settings
```

Use route-level code splitting.

---

# 32. Suggested Repository Structure

Monorepo-style structure:

```text
bank-analytics/
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── features/
│   │   ├── hooks/
│   │   ├── layouts/
│   │   ├── lib/
│   │   ├── pages/
│   │   ├── routes/
│   │   ├── services/
│   │   ├── theme/
│   │   ├── types/
│   │   └── utils/
│   └── ...
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── analytics/
│   │   ├── ml/
│   │   ├── imports/
│   │   ├── realtime/
│   │   ├── reports/
│   │   └── utils/
│   ├── migrations/
│   ├── tests/
│   └── ...
│
├── data/
│   ├── raw/
│   ├── staging/
│   ├── cleaned/
│   └── seeds/
│
├── docs/
├── docker/
├── docker-compose.yml
├── .env.example
└── README.md
```

---

# 33. Backend Layering

Keep clear boundaries:

```text
API Route
   ↓
Service
   ↓
Repository
   ↓
Database
```

Analytics:

```text
API
 ↓
Analytics Service
 ↓
Query / Pandas transformation
 ↓
Result schema
```

ML:

```text
API
 ↓
ML Service
 ↓
Feature preparation
 ↓
Model
 ↓
Evaluation
 ↓
Persist ML run
```

Do not put database queries and business logic directly inside route handlers.

---

# 34. Background Processing

Long operations should not block API requests.

Examples:

- DOCX migration;
- large Excel import;
- report generation;
- expensive analysis;
- model training.

Use a background worker.

Suitable options:

- Celery + Redis;
- Dramatiq + Redis;
- ARQ.

For this project, **Dramatiq + Redis** or **Celery + Redis** is appropriate.

Do not introduce multiple task systems.

Pick one.

---

# 35. Caching

Cache only computed/read-heavy data.

Candidates:

- dashboard summaries;
- bank comparison aggregates;
- metric definitions;
- repeated chart data.

Cache invalidation should occur when approved statistics change.

Pattern:

```text
Approved Data Changes
        ↓
Invalidate relevant Redis keys
        ↓
Publish realtime event
        ↓
Connected dashboards refetch
```

---

# 36. WebSocket Events

Suggested event names:

```text
import.started
import.progress
import.validation_completed
import.completed
import.failed

review.submitted
review.approved
review.rejected

statistics.updated

dashboard.invalidate

report.started
report.completed
report.failed

model.started
model.completed
model.failed
```

Use a structured envelope:

```json
{
  "event": "import.progress",
  "timestamp": "...",
  "data": {
    "import_id": "...",
    "percent": 72
  }
}
```

---

# 37. Data Science Notebook

Although the final product is a web application, include a reproducible research notebook or analysis package for the academic project.

Suggested notebooks:

```text
01_data_exploration.ipynb
02_data_cleaning.ipynb
03_descriptive_statistics.ipynb
04_feature_engineering.ipynb
05_forecasting_experiments.ipynb
06_anomaly_detection.ipynb
```

Important:

The web application logic should eventually live in reusable Python modules.

Do not leave important business logic only inside notebooks.

---

# 38. Academic Data Science Workflow

The student's report can present:

```text
1. Problem Definition
2. Data Collection
3. Data Understanding
4. Data Cleaning
5. Exploratory Data Analysis
6. Statistical Analysis
7. Feature Engineering
8. Model Selection
9. Model Evaluation
10. Web-System Integration
11. Results
12. Limitations
13. Future Work
```

The system itself becomes the practical implementation of this pipeline.

---

# 39. Important Dataset Limitation

The initial source frequently has only 3–5 annual observations per bank.

Therefore:

- do not claim deep learning;
- do not claim highly reliable future forecasts;
- do not claim bank-failure prediction;
- do not invent model accuracy;
- do not run complex models simply to call the system AI.

The academically correct approach is:

```text
Descriptive Statistics
      +
Trend Analysis
      +
Basic Forecasting
      +
Anomaly Detection
      +
Clear Limitations
```

As future yearly/quarterly/monthly data is added, stronger ML models can be introduced.

---

# 40. Data Cleaning Rules for the Initial DOCX

Create explicit cleaning rules.

Examples:

### Number separators

Possible inputs:

```text
1,000,000
1.000.000
15.50 Billion
15.50 ቢሊዮን
```

Normalize carefully based on context.

### Percentages

Possible forms:

```text
7%
0.07
7.0000000000000007E-2
```

Canonical percentage representation should be defined consistently.

Recommended storage:

```text
0.07
```

for 7%, with metric metadata indicating percentage.

### Negative values

Possible source representation:

```text
(72,666,893.27)
```

Interpret accounting parentheses as negative only where clearly applicable.

### Missing

Possible inputs:

```text
-
—
N/A
NA
blank
```

Normalize to `NULL`, not zero.

### Spreadsheet errors

Examples:

```text
#REF!
```

Store in staging, create an ERROR validation issue, and do not approve until resolved.

---

# 41. Import Staging

Never insert uploaded spreadsheet rows directly into production statistics.

Use staging:

```text
imports
    ↓
import_rows
    ↓
validation_issues
    ↓
human review
    ↓
approved statistic_values
```

This protects the main dataset.

---

# 42. Data Completeness Analytics

The portal should show data completeness.

Example:

```text
Bank: XYZ
2013: 8/12 metrics available
2014: 9/12
2015: 11/12
2016: 12/12
2017: 10/12
Completeness: 83%
```

This is useful because the source dataset is incomplete.

---

# 43. Search

Support global search over:

- bank names;
- metrics;
- years;
- reports;
- imports.

Use PostgreSQL search first.

Elasticsearch is unnecessary.

---

# 44. File Storage

For offline use, source files can initially be stored on the server filesystem.

Keep file metadata in PostgreSQL.

Suggested paths:

```text
storage/
├── sources/
├── imports/
├── reports/
└── exports/
```

Use UUID-based filenames internally.

Do not trust user-uploaded filenames.

Later, a compatible object-storage abstraction can be introduced if needed.

---

# 45. Logging and Observability

Log:

- application startup;
- API errors;
- authentication failures;
- imports;
- validation failures;
- report generation;
- model runs;
- WebSocket connections;
- database failures.

Use structured logging.

Do not log passwords or sensitive tokens.

---

# 46. Testing

Backend:

- unit tests;
- service tests;
- repository tests;
- API integration tests;
- import-parser tests;
- analytics tests;
- ML tests.

Frontend:

- component tests;
- validation tests;
- route tests;
- important workflow tests.

Critical end-to-end workflows:

```text
Login
Create bank
Enter yearly statistics
Submit
Review
Approve
Dashboard refreshes
Compare banks
Import Excel
Resolve validation issue
Generate report
Run supported forecast
```

---

# 47. Docker Compose Services

Recommended development/offline stack:

```yaml
services:
  frontend:
  backend:
  worker:
  postgres:
  redis:
  reverse-proxy:
```

For frontend development, Vite dev server can run separately.

For production, serve the compiled frontend through Nginx/Caddy.

---

# 48. Environment Configuration

Use environment variables.

Example categories:

```text
APP_ENV
APP_SECRET
DATABASE_URL
REDIS_URL
ACCESS_TOKEN_TTL
REFRESH_TOKEN_TTL
STORAGE_PATH
CORS_ORIGINS
LOG_LEVEL
```

Provide `.env.example`.

Never commit production secrets.

---

# 49. Localization

Because the source document is Amharic-heavy, design the system to support Amharic and English labels.

Metric definitions can include:

```text
name_en
name_am
```

Bank names may also contain both.

Do not rely on machine translation for core metric identifiers.

Internally use stable English metric codes.

Example:

```text
TOTAL_REVENUE
```

UI label:

```text
English: Total Revenue
Amharic: ጠቅላላ ገቢ
```

---

# 50. Performance

Initial data size is small, so prioritize correctness over premature optimization.

Still implement:

- database indexes;
- pagination;
- query aggregation;
- Redis caching;
- asynchronous I/O;
- background jobs for expensive work.

Do not introduce microservices.

A modular monolith is ideal.

---

# 51. Recommended Architecture Decision

Use a **modular monolith**.

```text
React SPA
    ↓
FastAPI Modular Monolith
    ├── Auth
    ├── Banks
    ├── Statistics
    ├── Imports
    ├── Reviews
    ├── Analytics
    ├── ML
    ├── Reports
    └── Realtime
    ↓
PostgreSQL + Redis
```

This is much easier to develop, test, deploy offline, and defend academically than microservices.

---

# 52. Development Phases

## Phase 1 — Foundation

- repository setup;
- Docker;
- PostgreSQL;
- Redis;
- FastAPI;
- React/Vite;
- Material UI theme;
- authentication;
- roles;
- base layout.

## Phase 2 — Data Model

- banks;
- metrics;
- units;
- currencies;
- yearly values;
- sources;
- branches;
- infrastructure.

## Phase 3 — Data Entry

- manual forms;
- validation;
- drafts;
- approval workflow.

## Phase 4 — Imports

- Excel/CSV;
- staging;
- preview;
- validation;
- error correction.

## Phase 5 — Initial DOCX Migration

- extraction;
- normalization;
- review dataset;
- seed import.

## Phase 6 — Analytics

- descriptive statistics;
- growth;
- ratios;
- trend calculations;
- charts.

## Phase 7 — Comparison

- bank comparison;
- rankings;
- normalized growth.

## Phase 8 — Realtime

- WebSocket;
- Redis Pub/Sub;
- import progress;
- dashboard invalidation.

## Phase 9 — ML

- forecasting eligibility;
- baseline models;
- evaluation;
- anomalies;
- model history.

## Phase 10 — Reports

- PDF;
- Excel;
- CSV.

## Phase 11 — Hardening

- audit;
- tests;
- backup;
- recovery;
- security;
- offline deployment documentation.

---

# 53. Definition of Done for MVP

The MVP is complete when an office user can:

1. log in;
2. select or create a bank;
3. enter yearly statistics;
4. save draft;
5. submit for review;
6. have a reviewer approve/reject it;
7. import an Excel file;
8. see validation issues;
9. correct issues;
10. view verified data on dashboards;
11. compare at least two banks;
12. view automatic descriptive analysis;
13. export at least CSV/Excel;
14. run a basic forecast only when enough data exists;
15. receive realtime progress/refresh notifications;
16. use the whole application without internet access.

---

# 54. Codex Implementation Rules

Codex should follow these rules during implementation:

1. Do not invent missing financial data.
2. Never convert missing values to zero automatically.
3. Preserve the original source value during import.
4. All monetary calculations must use decimal-safe types.
5. Use database migrations.
6. Use UUID identifiers.
7. Use async database access where practical.
8. Keep route handlers thin.
9. Put business logic in services.
10. Keep reusable analytics in pure Python modules.
11. Keep ML code separate from HTTP routes.
12. Validate all external input.
13. Do not bypass approval rules.
14. Approved historical values must be versioned/auditable.
15. Use PostgreSQL as source of truth.
16. Redis is cache/realtime infrastructure only.
17. Use WebSockets only for realtime events, not normal CRUD.
18. Use REST for normal CRUD and analytics requests.
19. Use Material UI consistently.
20. Avoid custom UI components when MUI already provides an appropriate component.
21. Use responsive layouts.
22. Use TypeScript strict mode.
23. Do not use `any` unless unavoidable and documented.
24. Keep API types/schemas explicit.
25. Add automated tests for important calculations.
26. Never present unsupported ML predictions as reliable facts.
27. Display data-quality warnings to users.
28. Keep the app fully functional offline.
29. Avoid cloud-only dependencies.
30. Do not introduce microservices for this project.
31. Keep the architecture easy to understand for a Data Science student defense.
32. Document important formulas.
33. Document model assumptions and limitations.
34. Maintain Amharic and English labels where needed.

---

# 55. Final Selected Stack

```text
FRONTEND
React 19.2+
Vite 8.x
TypeScript 5.9+ (latest stable)
React Router latest stable
Material UI v9+
MUI X where useful
TanStack Query
React Hook Form
Zod
ECharts/Recharts

BACKEND
Python
FastAPI
Pydantic v2
SQLAlchemy 2
Alembic
asyncpg

DATABASE
PostgreSQL

CACHE / REALTIME
Redis
WebSockets
Redis Pub/Sub

BACKGROUND JOBS
Dramatiq + Redis
(or Celery + Redis; choose one, do not use both)

DATA SCIENCE
pandas
NumPy
SciPy
scikit-learn
statsmodels
joblib

IMPORT / EXPORT
openpyxl
CSV
PDF report generator

DEPLOYMENT
Docker Compose
Nginx or Caddy
Linux server
Offline LAN first
VPS/server later
```

---

# 56. Backend Framework Decision

**Use FastAPI.**

For this specific project it offers the best balance between:

- Python Data Science ecosystem integration;
- clean APIs;
- async performance;
- PostgreSQL;
- Redis;
- WebSockets;
- automatic API documentation;
- validation;
- maintainability;
- offline deployment;
- future online deployment.

The project should therefore be implemented as:

```text
React + Vite + TypeScript + Material UI
                  ↓
               FastAPI
        ↙          ↓          ↘
 PostgreSQL      Redis      Python Analytics/ML
```

---

# 57. Final Product Vision

The final system should replace the current workflow of preparing long static statistical Word reports manually.

Instead:

```text
Office Staff
   ↓
Enter / Import Data
   ↓
Validate
   ↓
Reviewer Approves
   ↓
Database Updates
   ↓
Statistics Recalculate
   ↓
Dashboards Refresh
   ↓
Analytics + Forecasts + Anomalies
   ↓
Report Export
```

The most important requirement is **clean, traceable, verified data**.

Machine learning is a secondary layer built on top of trustworthy statistical data.

That is the correct architecture for this Data Science project.
