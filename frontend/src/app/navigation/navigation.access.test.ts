import { describe, expect, it } from 'vitest';

import { hasRoleAccess } from './navigation.access';

describe('hasRoleAccess', () => {
  it('allows every role when a module has no restriction', () => {
    expect(hasRoleAccess(undefined, ['VIEWER'])).toBe(true);
  });

  it('allows a role included by the module', () => {
    expect(hasRoleAccess(['ADMIN', 'REVIEWER'], ['VIEWER', 'REVIEWER'])).toBe(true);
  });

  it('rejects a role not included by the module', () => {
    expect(hasRoleAccess(['ADMIN'], ['ANALYST'])).toBe(false);
  });
});
