import {
  ChevronLeftRounded,
  ChevronRightRounded,
  CloseRounded,
  ExpandMoreRounded,
  LogoutRounded,
  MenuRounded,
  NotificationsNoneRounded,
  SearchRounded,
} from '@mui/icons-material';
import {
  AppBar,
  Avatar,
  Badge,
  Box,
  ButtonBase,
  Divider,
  Drawer,
  IconButton,
  InputAdornment,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Menu,
  MenuItem,
  Stack,
  TextField,
  Toolbar,
  Tooltip,
  Typography,
  alpha,
} from '@mui/material';
import { useMemo, useState, type MouseEvent } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { hasPermissionAccess, hasRoleAccess } from '../app/navigation/navigation.access';
import { navigationSections } from '../app/navigation/navigation.config';
import { useAuth } from '../features/auth/context/useAuth';
import { ROLE_LABELS } from '../features/auth/model/auth.types';
import { OrganizationLogo } from '../shared/components/OrganizationLogo';
import { banklyticsApi } from '../shared/api/banklyticsApi';

const expandedDrawerWidth = 272;
const collapsedDrawerWidth = 80;

export function DashboardLayout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [menuAnchor, setMenuAnchor] = useState<HTMLElement | null>(null);
  const [notificationAnchor, setNotificationAnchor] = useState<HTMLElement | null>(null);
  const { session, signOut } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();
  const notifications = useQuery({ queryKey: ['notifications'], queryFn: banklyticsApi.notifications.list, refetchInterval: 60_000 });
  const markRead = useMutation({ mutationFn: banklyticsApi.notifications.read, onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['notifications'] }) });
  const markAllRead = useMutation({ mutationFn: banklyticsApi.notifications.readAll, onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['notifications'] }) });
  const unreadCount = (notifications.data ?? []).filter((item) => !item.read_at).length;

  const currentLabel = useMemo(() => {
    const item = navigationSections
      .flatMap((section) => section.items)
      .find((candidate) => location.pathname.startsWith(candidate.path));
    return item?.label ?? 'AAPDC';
  }, [location.pathname]);

  if (!session) {
    return null;
  }

  const visibleSections = navigationSections
    .filter((section) => hasRoleAccess(section.roles, session.user.roles) && hasPermissionAccess(section.permission, session.user.permissions))
    .map((section) => ({
      ...section,
      items: section.items.filter((item) =>
        hasRoleAccess(item.roles, session.user.roles) && hasPermissionAccess(item.permission, session.user.permissions),
      ),
    }))
    .filter((section) => section.items.length > 0);

  const handleProfileMenu = (event: MouseEvent<HTMLElement>) => {
    setMenuAnchor(event.currentTarget);
  };

  const handleSignOut = async () => {
    setMenuAnchor(null);
    await signOut();
    navigate('/login', { replace: true });
  };

  const renderDrawer = (collapsed: boolean) => (
    <Stack
      sx={{
        height: '100%',
        position: 'relative',
        bgcolor: 'background.paper',
        color: 'text.primary',
        borderRight: '1px solid',
        borderColor: 'divider',
      }}
    >
      <Tooltip title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} placement="right">
        <IconButton
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          onClick={() => setSidebarCollapsed((current) => !current)}
          disableRipple
          sx={{
            position: 'absolute',
            zIndex: 2,
            top: 20,
            right: -32,
            display: { xs: 'none', lg: 'inline-flex' },
            width: 32,
            height: 36,
            borderRadius: 0,
            border: '1px solid',
            borderLeft: 0,
            borderColor: 'divider',
            bgcolor: 'background.paper',
            color: 'text.secondary',
            '&:hover': {
              bgcolor: 'primary.main',
              borderColor: 'primary.main',
              color: 'primary.contrastText',
            },
          }}
        >
          {collapsed ? <ChevronRightRounded fontSize="small" /> : <ChevronLeftRounded fontSize="small" />}
        </IconButton>
      </Tooltip>
      <Stack
        sx={{
          minHeight: 76,
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: collapsed ? 'center' : 'flex-start',
          gap: 1.25,
          px: collapsed ? 0.5 : 2.25,
        }}
      >
        <OrganizationLogo size={collapsed ? 36 : 46} />
        {!collapsed ? (
          <Box sx={{ minWidth: 0 }}>
            <Typography variant="h3" sx={{ lineHeight: 1.15 }}>
              AAPDC
            </Typography>
            <Typography variant="caption" color="text.secondary" noWrap>
              Statistics portal
            </Typography>
          </Box>
        ) : null}
        <IconButton
          aria-label="Close navigation"
          onClick={() => setMobileOpen(false)}
          sx={{ ml: 'auto', display: { lg: 'none' } }}
        >
          <CloseRounded />
        </IconButton>
      </Stack>

      <Divider />

      <Box
        sx={{
          flex: 1,
          overflowY: 'auto',
          overflowX: 'hidden',
          scrollbarWidth: 'none',
          '&::-webkit-scrollbar': { display: 'none' },
          px: 0,
          py: 1.75,
        }}
      >
        {visibleSections.map((section) => (
          <Box key={section.label} sx={{ mb: collapsed ? 1.25 : 2.25 }}>
            {!collapsed ? (
              <Typography
                variant="overline"
                color="text.secondary"
                sx={{ px: 3, fontSize: '0.67rem' }}
              >
                {section.label}
              </Typography>
            ) : null}
            <List disablePadding sx={{ mt: collapsed ? 0 : 0.5 }} aria-label={section.label}>
              {section.items.map((item) => {
                const Icon = item.icon;
                return (
                  <Tooltip key={item.path} title={collapsed ? item.label : ''} placement="right" arrow>
                    <ListItemButton
                      component={NavLink}
                      to={item.path}
                      aria-label={item.label}
                      onClick={() => setMobileOpen(false)}
                      sx={{
                        width: '100%',
                        minHeight: collapsed ? 48 : 42,
                        mx: 0,
                        mb: collapsed ? 0.75 : 0.4,
                        px: collapsed ? 0 : 2,
                        borderRadius: 0,
                        justifyContent: collapsed ? 'center' : 'flex-start',
                        color: 'text.secondary',
                        '& .MuiListItemIcon-root': { color: 'inherit' },
                        '&.active': (theme) => ({
                          color: 'primary.dark',
                          bgcolor: alpha(theme.palette.primary.main, 0.1),
                          '&:before': {
                            content: '""',
                            width: 3,
                            height: '100%',
                            bgcolor: 'primary.main',
                            position: 'absolute',
                            left: 0,
                            top: 0,
                          },
                        }),
                        '&:hover': { bgcolor: 'action.hover', color: 'text.primary' },
                      }}
                    >
                      <ListItemIcon sx={{ minWidth: collapsed ? 0 : 38, justifyContent: 'center' }}>
                        <Icon fontSize="small" />
                      </ListItemIcon>
                      {!collapsed ? (
                        <ListItemText
                          primary={
                            <Typography sx={{ fontSize: '0.9rem', fontWeight: 570 }}>
                              {item.label}
                            </Typography>
                          }
                        />
                      ) : null}
                    </ListItemButton>
                  </Tooltip>
                );
              })}
            </List>
          </Box>
        ))}
      </Box>

      <Box sx={{ p: collapsed ? 1 : 1.5, borderTop: '1px solid', borderColor: 'divider' }}>
        <Tooltip title={collapsed ? `${session.user.fullName} · ${ROLE_LABELS[session.user.role]}` : ''} placement="right" arrow>
          <ButtonBase
            onClick={handleProfileMenu}
            aria-label="Open profile menu"
            sx={{
              width: '100%',
              p: collapsed ? 0.6 : 1.2,
              borderRadius: 2,
              justifyContent: collapsed ? 'center' : 'flex-start',
              textAlign: 'left',
              '&:hover': { bgcolor: 'action.hover' },
            }}
          >
            <Avatar sx={{ width: 38, height: 38, bgcolor: 'primary.main', color: 'primary.contrastText', fontSize: 14, fontWeight: 800 }}>
              {session.user.initials}
            </Avatar>
            {!collapsed ? (
              <>
                <Box sx={{ ml: 1.25, minWidth: 0, flex: 1 }}>
                  <Typography variant="body2" noWrap sx={{ fontWeight: 700 }}>
                    {session.user.fullName}
                  </Typography>
                  <Typography variant="caption" color="text.secondary" noWrap sx={{ display: 'block' }}>
                    {ROLE_LABELS[session.user.role]}
                  </Typography>
                </Box>
                <ExpandMoreRounded fontSize="small" />
              </>
            ) : null}
          </ButtonBase>
        </Tooltip>
      </Box>
    </Stack>
  );

  const desktopDrawerWidth = sidebarCollapsed ? collapsedDrawerWidth : expandedDrawerWidth;

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default' }}>
      <AppBar
        color="inherit"
        position="fixed"
        sx={{
          width: { lg: `calc(100% - ${desktopDrawerWidth}px)` },
          ml: { lg: `${desktopDrawerWidth}px` },
          borderBottom: '1px solid',
          borderColor: 'divider',
          boxShadow: 'none',
          bgcolor: 'background.paper',
          transition: (theme) => theme.transitions.create(['width', 'margin-left']),
        }}
      >
        <Toolbar sx={{ minHeight: { xs: 64, md: 72 }, pl: { lg: 6 } }}>
          <IconButton
            onClick={() => setMobileOpen(true)}
            sx={{ mr: 1, display: { lg: 'none' } }}
            aria-label="Open navigation"
          >
            <MenuRounded />
          </IconButton>
          <Typography variant="h3" sx={{ minWidth: { md: 180 } }}>
            {currentLabel}
          </Typography>
          <Box sx={{ flex: 1 }} />
          <TextField
            placeholder="Search banks, reports…"
            aria-label="Global search"
            sx={{ width: 280, display: { xs: 'none', md: 'block' }, mr: 1 }}
            slotProps={{
              input: {
                startAdornment: (
                  <InputAdornment position="start">
                    <SearchRounded fontSize="small" />
                  </InputAdornment>
                ),
              },
            }}
          />
          <Tooltip title="Notifications">
            <IconButton aria-label="Notifications" onClick={(event) => setNotificationAnchor(event.currentTarget)}>
              <Badge color="warning" badgeContent={unreadCount} max={9}>
                <NotificationsNoneRounded />
              </Badge>
            </IconButton>
          </Tooltip>
        </Toolbar>
      </AppBar>

      <Box component="nav" aria-label="Primary navigation">
        <Drawer
          variant="temporary"
          open={mobileOpen}
          onClose={() => setMobileOpen(false)}
          ModalProps={{ keepMounted: true }}
          sx={{
            display: { xs: 'block', lg: 'none' },
            '& .MuiDrawer-paper': { width: expandedDrawerWidth, border: 0 },
          }}
        >
          {renderDrawer(false)}
        </Drawer>
        <Drawer
          variant="permanent"
          open
          sx={{
            display: { xs: 'none', lg: 'block' },
            '& .MuiDrawer-paper': {
              width: desktopDrawerWidth,
              border: 0,
              overflow: 'visible',
              transition: (theme) => theme.transitions.create('width'),
            },
          }}
        >
          {renderDrawer(sidebarCollapsed)}
        </Drawer>
      </Box>

      <Box
        component="main"
        sx={{
          ml: { lg: `${desktopDrawerWidth}px` },
          pt: { xs: '64px', md: '72px' },
          minHeight: '100vh',
          transition: (theme) => theme.transitions.create('margin-left'),
        }}
      >
        <Box sx={{ p: { xs: 2, md: 3, xl: 4 }, maxWidth: 1640, mx: 'auto' }}>
          <Outlet />
        </Box>
      </Box>

      <Menu
        anchorEl={menuAnchor}
        open={Boolean(menuAnchor)}
        onClose={() => setMenuAnchor(null)}
        anchorOrigin={{ vertical: 'top', horizontal: 'right' }}
        transformOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <MenuItem onClick={handleSignOut}>
          <LogoutRounded fontSize="small" sx={{ mr: 1.25 }} />
          Sign out
        </MenuItem>
      </Menu>
      <Menu
        anchorEl={notificationAnchor}
        open={Boolean(notificationAnchor)}
        onClose={() => setNotificationAnchor(null)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        transformOrigin={{ vertical: 'top', horizontal: 'right' }}
        slotProps={{ paper: { sx: { width: 360, maxWidth: 'calc(100vw - 24px)' } } }}
      >
        <Stack direction="row" sx={{ px: 2, py: 1, alignItems: 'center' }}><Typography sx={{ fontWeight: 700 }}>Notifications</Typography>{unreadCount ? <ButtonBase sx={{ ml: 'auto', color: 'primary.main', fontSize: 13 }} onClick={() => markAllRead.mutate()}>Mark all read</ButtonBase> : null}</Stack>
        <Divider />
        {(notifications.data ?? []).length ? (notifications.data ?? []).slice(0, 8).map((item) => <MenuItem key={item.id} onClick={() => { if (!item.read_at) markRead.mutate(item.id); setNotificationAnchor(null); if (item.link) navigate(item.link); }} sx={{ whiteSpace: 'normal', alignItems: 'flex-start', py: 1.25, bgcolor: item.read_at ? undefined : 'action.hover' }}><Box><Typography variant="body2" sx={{ fontWeight: item.read_at ? 500 : 700 }}>{item.title}</Typography><Typography variant="caption" color="text.secondary">{item.message}</Typography></Box></MenuItem>) : <MenuItem disabled>No notifications</MenuItem>}
      </Menu>
    </Box>
  );
}
