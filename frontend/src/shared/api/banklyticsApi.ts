import { apiDownload, apiRequest, apiRequestWithMeta } from './apiClient';
import type {
  ApiRole,
  ApiUser,
  ApiUserCreated,
  AuditLog,
  Bank,
  BankAnalytics,
  BankInfrastructure,
  BranchStatistic,
  Currency,
  ComparisonAnalytics,
  ComparisonMode,
  DashboardAnalytics,
  DocumentCoverage,
  Forecast,
  ImportBatch,
  Metric,
  ReportFilters,
  ReportFormat,
  ReportHistory,
  ReportSummary,
  Statistic,
  StatisticSource,
  StatisticStatus,
  SubmissionCycle,
  Notification,
  Unit,
} from './backend.types';

function queryString(values: Record<string, string | number | boolean | readonly string[] | null | undefined>) {
  const parameters = new URLSearchParams();
  Object.entries(values).forEach(([key, value]) => {
    if (value !== null && value !== undefined && value !== '') {
      if (Array.isArray(value)) value.forEach((item) => parameters.append(key, item));
      else parameters.set(key, String(value));
    }
  });
  const query = parameters.toString();
  return query ? `?${query}` : '';
}

export const banklyticsApi = {
  users: {
    list: (filters: { search?: string; role?: string; status?: string } = {}) =>
      apiRequestWithMeta<ApiUser[]>(`/users${queryString({ page_size: 100, ...filters })}`),
    create: (payload: Record<string, unknown>) =>
      apiRequest<ApiUserCreated>('/users', { method: 'POST', body: payload }),
    update: (userId: string, payload: Record<string, unknown>) =>
      apiRequest<ApiUser>(`/users/${userId}`, { method: 'PATCH', body: payload }),
    resetPassword: (userId: string) =>
      apiRequest<{ user_id: string; one_time_password: string }>(
        `/users/${userId}/reset-password`,
        { method: 'POST' },
      ),
  },
  roles: {
    list: () => apiRequest<ApiRole[]>('/roles'),
  },
  banks: {
    list: (search = '') =>
      apiRequestWithMeta<Bank[]>(`/banks${queryString({ page_size: 100, search })}`),
    create: (payload: Record<string, unknown>) =>
      apiRequest<Bank>('/banks', { method: 'POST', body: payload }),
    update: (bankId: string, payload: Record<string, unknown>) =>
      apiRequest<Bank>(`/banks/${bankId}`, { method: 'PATCH', body: payload }),
    uploadLogo: (bankId: string, logo: File) => {
      const body = new FormData();
      body.append('logo', logo);
      return apiRequest<Bank>(`/banks/${bankId}/logo`, { method: 'POST', body });
    },
    branches: (bankId: string) => apiRequest<BranchStatistic[]>(`/banks/${bankId}/branches`),
    createBranch: (bankId: string, payload: Record<string, unknown>) =>
      apiRequest<BranchStatistic>(`/banks/${bankId}/branches`, {
        method: 'POST',
        body: payload,
      }),
    infrastructure: (bankId: string) =>
      apiRequest<BankInfrastructure[]>(`/banks/${bankId}/infrastructure`),
    createInfrastructure: (bankId: string, payload: Record<string, unknown>) =>
      apiRequest<BankInfrastructure>(`/banks/${bankId}/infrastructure`, {
        method: 'POST',
        body: payload,
      }),
  },
  catalogs: {
    metrics: () => apiRequest<Metric[]>('/metrics'),
    units: () => apiRequest<Unit[]>('/units'),
    currencies: () => apiRequest<Currency[]>('/currencies'),
    createMetric: (payload: Record<string, unknown>) =>
      apiRequest<Metric>('/metrics', { method: 'POST', body: payload }),
    createUnit: (payload: Record<string, unknown>) =>
      apiRequest<Unit>('/units', { method: 'POST', body: payload }),
    createCurrency: (payload: Record<string, unknown>) =>
      apiRequest<Currency>('/currencies', { method: 'POST', body: payload }),
    updateMetric: (metricId: string, payload: Record<string, unknown>) =>
      apiRequest<Metric>(`/metrics/${metricId}`, { method: 'PATCH', body: payload }),
  },
  sources: {
    list: () => apiRequestWithMeta<StatisticSource[]>('/sources?page_size=100'),
    create: (payload: Record<string, unknown>) =>
      apiRequest<StatisticSource>('/sources', { method: 'POST', body: payload }),
  },
  documents: {
    list: (filters: { bank_id?: string; year?: number; calendar_system?: string } = {}) =>
      apiRequest<StatisticSource[]>(`/documents${queryString(filters)}`),
    coverage: (year: number, calendarSystem = 'ETHIOPIAN') =>
      apiRequest<DocumentCoverage>(`/documents/coverage${queryString({ year, calendar_system: calendarSystem })}`),
    upload: (payload: { bank_id: string; year: number; calendar_system: string; title: string; notes?: string; file: File }) => {
      const body = new FormData();
      body.append('bank_id', payload.bank_id);
      body.append('year', String(payload.year));
      body.append('calendar_system', payload.calendar_system);
      body.append('title', payload.title);
      if (payload.notes) body.append('notes', payload.notes);
      body.append('file', payload.file);
      return apiRequest<StatisticSource>('/documents', { method: 'POST', body });
    },
    download: (documentId: string) => apiDownload(`/documents/${documentId}/download`),
  },
  statistics: {
    list: (
      filters: {
        bank_id?: string;
        metric_code?: string;
        year?: number;
        status?: StatisticStatus;
        current_verified_only?: boolean;
        page?: number;
        page_size?: number;
      } = {},
    ) =>
      apiRequestWithMeta<Statistic[]>(
        `/statistics${queryString({ page_size: 100, ...filters })}`,
      ),
    create: (payload: Record<string, unknown>) =>
      apiRequest<Statistic>('/statistics', { method: 'POST', body: payload }),
    update: (statisticId: string, payload: Record<string, unknown>) =>
      apiRequest<Statistic>(`/statistics/${statisticId}`, { method: 'PATCH', body: payload }),
    submit: (statisticId: string) =>
      apiRequest<Statistic>(`/statistics/${statisticId}/submit`, { method: 'POST' }),
    createRevision: (statisticId: string, reason: string) =>
      apiRequest<Statistic>(`/statistics/${statisticId}/revisions`, {
        method: 'POST',
        body: { reason },
      }),
    requestReview: (statisticId: string, reason: string) =>
      apiRequest<Statistic>(`/statistics/${statisticId}/review-requests`, {
        method: 'POST',
        body: { reason },
      }),
    approve: (statisticId: string, payload: Record<string, unknown> = {}) =>
      apiRequest<Statistic>(`/statistics/${statisticId}/approve`, {
        method: 'POST',
        body: payload,
      }),
    reject: (statisticId: string, payload: Record<string, unknown>) =>
      apiRequest<Statistic>(`/statistics/${statisticId}/reject`, {
        method: 'POST',
        body: payload,
      }),
  },
  analytics: {
    dashboard: (filters: {
      bank_id?: string;
      year_from?: number;
      year_to?: number;
      ranking_year?: number;
    } = {}) =>
      apiRequest<DashboardAnalytics>(`/analytics/dashboard${queryString(filters)}`),
    bank: (
      bankId: string,
      filters: { metric_codes?: string[]; year_from?: number; year_to?: number } = {},
    ) => apiRequest<BankAnalytics>(`/analytics/banks/${bankId}${queryString(filters)}`),
    compare: (filters: {
      bank_ids: string[];
      metric_codes: string[];
      year_from?: number;
      year_to?: number;
      mode: ComparisonMode;
    }) => apiRequest<ComparisonAnalytics>(`/analytics/compare${queryString(filters)}`),
  },
  forecasts: {
    get: (filters: { bank_id: string; metric_code: string; year_from?: number; year_to?: number; horizon: number; method: 'LINEAR' | 'CAGR' }) =>
      apiRequest<Forecast>(`/forecasts${queryString(filters)}`),
  },
  imports: {
    list: () => apiRequest<ImportBatch[]>('/imports'),
    preview: (file: File) => { const body = new FormData(); body.append('file', file); return apiRequest<ImportBatch>('/imports/preview', { method: 'POST', body }); },
    commit: (batchId: string) => apiRequest<ImportBatch>(`/imports/${batchId}/commit`, { method: 'POST' }),
    errors: (batchId: string) => apiDownload(`/imports/${batchId}/errors`),
  },
  cycles: {
    list: () => apiRequest<SubmissionCycle[]>('/submission-cycles'),
    create: (payload: Record<string, unknown>) => apiRequest<SubmissionCycle>('/submission-cycles', { method: 'POST', body: payload }),
    update: (cycleId: string, status: 'OPEN' | 'CLOSED') => apiRequest<SubmissionCycle>(`/submission-cycles/${cycleId}`, { method: 'PATCH', body: { status } }),
    remind: (cycleId: string) => apiRequest<{ recipients: number }>(`/submission-cycles/${cycleId}/reminders`, { method: 'POST' }),
  },
  notifications: {
    list: () => apiRequest<Notification[]>('/notifications'),
    read: (id: string) => apiRequest<Notification>(`/notifications/${id}/read`, { method: 'POST' }),
    readAll: () => apiRequest<{ ok: boolean }>('/notifications/read-all', { method: 'POST' }),
  },
  reports: {
    summary: (filters: ReportFilters = {}) =>
      apiRequest<ReportSummary>(`/reports/summary${queryString({ ...filters })}`),
    history: () => apiRequest<ReportHistory[]>('/reports/history'),
    download: (format: ReportFormat, filters: ReportFilters = {}) =>
      apiDownload(`/reports/export${queryString({ format, ...filters })}`),
  },
  audit: {
    list: (filters: { action?: string; entity_type?: string } = {}) =>
      apiRequestWithMeta<AuditLog[]>(
        `/audit-logs${queryString({ page_size: 100, ...filters })}`,
      ),
  },
};
