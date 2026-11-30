import type { SvgIconComponent } from '@mui/icons-material';

import type { Permission, UserRole } from '../../features/auth/model/auth.types';

export interface NavigationItem {
  label: string;
  path: string;
  icon: SvgIconComponent;
  roles?: readonly UserRole[];
  permission?: Permission;
}

export interface NavigationSection {
  label: string;
  items: NavigationItem[];
  roles?: readonly UserRole[];
  permission?: Permission;
}
