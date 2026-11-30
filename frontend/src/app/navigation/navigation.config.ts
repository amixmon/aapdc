import {
  AccountBalanceRounded,
  AnalyticsRounded,
  AssessmentRounded,
  CompareArrowsRounded,
  DashboardRounded,
  FactCheckRounded,
  HealthAndSafetyRounded,
  ManageAccountsRounded,
  PublishRounded,
  ShieldRounded,
  TuneRounded,
  HistoryRounded,
  AutoGraphRounded,
  UploadFileRounded,
  EventAvailableRounded,
  FolderCopyRounded,
} from '@mui/icons-material';

import type { NavigationSection } from './navigation.types';

export const navigationSections: NavigationSection[] = [
  {
    label: 'Workspace',
    items: [
      { label: 'Dashboard', path: '/dashboard', icon: DashboardRounded },
      { label: 'Banks', path: '/banks', icon: AccountBalanceRounded },
      {
        label: 'Data entry',
        path: '/data-entry',
        icon: PublishRounded,
        roles: ['ADMIN', 'DATA_ENTRY_OFFICER'],
      },
      { label: 'Import data', path: '/imports', icon: UploadFileRounded, permission: 'imports:manage' },
      { label: 'Submission cycles', path: '/submission-cycles', icon: EventAvailableRounded },
      { label: 'Source documents', path: '/documents', icon: FolderCopyRounded },
      {
        label: 'Reviews',
        path: '/reviews',
        icon: FactCheckRounded,
        roles: ['ADMIN', 'REVIEWER'],
      },
    ],
  },
  {
    label: 'Intelligence',
    items: [
      {
        label: 'Analytics',
        path: '/analytics',
        icon: AnalyticsRounded,
        roles: ['ADMIN', 'DATA_ENTRY_OFFICER', 'REVIEWER', 'ANALYST', 'VIEWER'],
      },
      { label: 'Forecasts', path: '/forecasts', icon: AutoGraphRounded },
      {
        label: 'Compare banks',
        path: '/compare',
        icon: CompareArrowsRounded,
      },
      {
        label: 'Reports',
        path: '/reports',
        icon: AssessmentRounded,
      },
      {
        label: 'Data quality',
        path: '/data-quality',
        icon: HealthAndSafetyRounded,
        roles: ['ADMIN', 'REVIEWER', 'ANALYST'],
      },
    ],
  },
  {
    label: 'Administration',
    roles: ['ADMIN'],
    items: [
      { label: 'Users', path: '/admin/users', icon: ManageAccountsRounded, permission: 'users:manage' },
      { label: 'Roles', path: '/admin/roles', icon: ShieldRounded },
      { label: 'Catalogs', path: '/admin/catalogs', icon: TuneRounded },
      { label: 'Audit log', path: '/admin/audit', icon: HistoryRounded },
    ],
  },
];
