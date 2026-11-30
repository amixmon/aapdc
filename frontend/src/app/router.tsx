import { lazy, Suspense, type ReactNode } from 'react';
import { Navigate, createBrowserRouter } from 'react-router-dom';

import { GuestOnly } from '../features/auth/components/GuestOnly';
import { RequireAuth } from '../features/auth/components/RequireAuth';
import { RequireRole } from '../features/auth/components/RequireRole';
import { RequirePermission } from '../features/auth/components/RequirePermission';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { RouteLoader } from '../shared/components/RouteLoader';
import { NotFoundPage } from '../shared/pages/NotFoundPage';
import { UnauthorizedPage } from '../shared/pages/UnauthorizedPage';

const LoginPage = lazy(() =>
  import('../features/auth/pages/LoginPage').then((module) => ({ default: module.LoginPage })),
);
const DashboardPage = lazy(() =>
  import('../features/dashboard/pages/DashboardPage').then((module) => ({ default: module.DashboardPage })),
);
const UsersPage = lazy(() =>
  import('../features/admin/users/pages/UsersPage').then((module) => ({ default: module.UsersPage })),
);
const RolesPage = lazy(() =>
  import('../features/admin/roles/pages/RolesPage').then((module) => ({ default: module.RolesPage })),
);
const CatalogsPage = lazy(() =>
  import('../features/admin/catalogs/pages/CatalogsPage').then((module) => ({ default: module.CatalogsPage })),
);
const AuditPage = lazy(() =>
  import('../features/admin/audit/pages/AuditPage').then((module) => ({ default: module.AuditPage })),
);
const BanksPage = lazy(() =>
  import('../features/banks/pages/BanksPage').then((module) => ({ default: module.BanksPage })),
);
const BankDetailPage = lazy(() =>
  import('../features/banks/pages/BankDetailPage').then((module) => ({ default: module.BankDetailPage })),
);
const DataEntryPage = lazy(() =>
  import('../features/statistics/pages/DataEntryPage').then((module) => ({ default: module.DataEntryPage })),
);
const ReviewsPage = lazy(() =>
  import('../features/statistics/pages/ReviewsPage').then((module) => ({ default: module.ReviewsPage })),
);
const DataQualityPage = lazy(() =>
  import('../features/statistics/pages/DataQualityPage').then((module) => ({ default: module.DataQualityPage })),
);
const AnalyticsPage = lazy(() =>
  import('../features/analytics/pages/AnalyticsPage').then((module) => ({ default: module.AnalyticsPage })),
);
const ComparePage = lazy(() =>
  import('../features/analytics/pages/ComparePage').then((module) => ({ default: module.ComparePage })),
);
const ReportsPage = lazy(() =>
  import('../features/reports/pages/ReportsPage').then((module) => ({ default: module.ReportsPage })),
);
const ForecastsPage = lazy(() => import('../features/forecasts/pages/ForecastsPage').then((module) => ({ default: module.ForecastsPage })));
const ImportsPage = lazy(() => import('../features/imports/pages/ImportsPage').then((module) => ({ default: module.ImportsPage })));
const SubmissionCyclesPage = lazy(() => import('../features/submissions/pages/SubmissionCyclesPage').then((module) => ({ default: module.SubmissionCyclesPage })));
const DocumentsPage = lazy(() => import('../features/documents/pages/DocumentsPage').then((module) => ({ default: module.DocumentsPage })));

function loadRoute(element: ReactNode) {
  return <Suspense fallback={<RouteLoader />}>{element}</Suspense>;
}

export const router = createBrowserRouter([
  {
    path: '/login',
    element: (
      <GuestOnly>
        {loadRoute(<LoginPage />)}
      </GuestOnly>
    ),
  },
  {
    element: <RequireAuth />,
    children: [
      {
        element: <DashboardLayout />,
        children: [
          { index: true, element: <Navigate to="/dashboard" replace /> },
          { path: '/dashboard', element: loadRoute(<DashboardPage />) },
          { path: '/banks', element: loadRoute(<BanksPage />) },
          { path: '/banks/:bankId', element: loadRoute(<BankDetailPage />) },
          { path: '/compare', element: loadRoute(<ComparePage />) },
          { path: '/reports', element: loadRoute(<ReportsPage />) },
          { path: '/forecasts', element: loadRoute(<ForecastsPage />) },
          { path: '/submission-cycles', element: loadRoute(<SubmissionCyclesPage />) },
          { path: '/documents', element: loadRoute(<DocumentsPage />) },
          {
            element: <RequirePermission permission="imports:manage" />,
            children: [{ path: '/imports', element: loadRoute(<ImportsPage />) }],
          },
          {
            element: <RequireRole allowedRoles={['ADMIN', 'DATA_ENTRY_OFFICER']} />,
            children: [
              {
                path: '/data-entry',
                element: loadRoute(<DataEntryPage />),
              },
            ],
          },
          {
            element: <RequireRole allowedRoles={['ADMIN', 'REVIEWER']} />,
            children: [
              {
                path: '/reviews',
                element: loadRoute(<ReviewsPage />),
              },
            ],
          },
          {
            element: <RequireRole allowedRoles={['ADMIN', 'DATA_ENTRY_OFFICER', 'REVIEWER', 'ANALYST', 'VIEWER']} />,
            children: [
              {
                path: '/analytics',
                element: loadRoute(<AnalyticsPage />),
              },
            ],
          },
          {
            element: <RequireRole allowedRoles={['ADMIN', 'REVIEWER', 'ANALYST']} />,
            children: [
              {
                path: '/data-quality',
                element: loadRoute(<DataQualityPage />),
              },
            ],
          },
          {
            element: <RequireRole allowedRoles={['ADMIN']} />,
            children: [
              { path: '/admin/users', element: loadRoute(<UsersPage />) },
              { path: '/admin/roles', element: loadRoute(<RolesPage />) },
              { path: '/admin/catalogs', element: loadRoute(<CatalogsPage />) },
              { path: '/admin/audit', element: loadRoute(<AuditPage />) },
            ],
          },
          { path: '/unauthorized', element: <UnauthorizedPage /> },
          { path: '*', element: <NotFoundPage /> },
        ],
      },
    ],
  },
], {
  basename: import.meta.env.BASE_URL.replace(/\/$/, '') || '/',
});
