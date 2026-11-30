import { render, screen } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router-dom';
import { describe, expect, it } from 'vitest';

import { AuthContext, type AuthContextValue } from '../context/auth.context';
import type { UserRole } from '../model/auth.types';
import { RequireRole } from './RequireRole';

function renderProtectedRoute(role: UserRole) {
  const context: AuthContextValue = {
    isAuthenticated: true,
    session: {
      accessToken: 'test-token',
      refreshToken: 'test-refresh-token',
      expiresAt: new Date(Date.now() + 900_000).toISOString(),
      user: {
        id: 'test-user',
        fullName: 'Test User',
        email: 'test@banklytics.et',
        role,
        roles: [role],
        status: 'ACTIVE',
        lastActiveAt: null,
        initials: 'TU',
        permissions: ['portal:view'],
        bankId: null,
      },
    },
    signIn: async () => Promise.resolve(),
    signOut: async () => Promise.resolve(),
  };

  const router = createMemoryRouter(
    [
      {
        element: (
          <AuthContext.Provider value={context}>
            <RequireRole allowedRoles={['ADMIN']} />
          </AuthContext.Provider>
        ),
        children: [{ path: '/admin', element: <div>Admin content</div> }],
      },
      { path: '/unauthorized', element: <div>Access restricted</div> },
    ],
    { initialEntries: ['/admin'] },
  );

  render(<RouterProvider router={router} />);
}

describe('RequireRole', () => {
  it('renders protected content for an allowed role', async () => {
    renderProtectedRoute('ADMIN');
    expect(await screen.findByText('Admin content')).toBeInTheDocument();
  });

  it('redirects a disallowed role', async () => {
    renderProtectedRoute('ANALYST');
    expect(await screen.findByText('Access restricted')).toBeInTheDocument();
  });
});
