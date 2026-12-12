import React, { useState } from 'react';
import { AppRoute, DemoUser } from '../types';
import { Icon } from './Icon';

interface AppFooterProps {
  variant?: 'dark' | 'light' | 'light-low';
}

export function AppFooter({ variant = 'light-low' }: AppFooterProps) {
  const styles = {
    dark: 'bg-dark-surface border-dark-outline-variant text-dark-on-surface-variant px-gutter-xl py-gutter-md',
    light:
      'bg-light-surface-container-lowest border-light-outline-variant text-light-on-surface-variant px-gutter-xl py-gutter-md',
    'light-low':
      'bg-light-surface-container-low border-light-outline-variant text-light-on-surface-variant px-gutter-lg py-gutter-sm',
  }[variant];

  return (
    <footer className={`w-full border-t text-center ${styles}`}>
      <p className="text-body-sm">
        SURAKSHA NET supplements, and does not replace, official emergency services.
      </p>
    </footer>
  );
}

interface ConnectivityPillProps {
  isOnline: boolean;
  onToggle?: () => void;
}

export function ConnectivityPill({ isOnline, onToggle }: ConnectivityPillProps) {
  const baseClass = isOnline
    ? 'bg-resolved-tint text-on-resolved-tint'
    : 'bg-warning-tint text-on-warning-tint';

  if (!onToggle) {
    return (
      <span className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full ${baseClass}`}>
        <Icon name={isOnline ? 'wifi' : 'wifi_off'} className="text-body-sm" />
        <span className="text-label-sm">{isOnline ? 'Online' : 'Offline'}</span>
      </span>
    );
  }

  return (
    <button
      type="button"
      onClick={onToggle}
      title={isOnline ? 'Click to simulate offline mode' : 'Click to reconnect online'}
      className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full cursor-pointer transition-opacity duration-state-change hover:opacity-85 ${baseClass}`}
    >
      <Icon name={isOnline ? 'wifi' : 'wifi_off'} className="text-body-sm" />
      <span className="text-label-sm">{isOnline ? 'Online' : 'Offline'}</span>
    </button>
  );
}

export type StudentTab = 'home' | 'reports' | 'alerts' | 'contacts';

interface StudentShellProps {
  activeTab?: StudentTab;
  hideBottomNav?: boolean;
  hideMenuButton?: boolean;
  user: DemoUser;
  isOnline: boolean;
  unreadAlertCount: number;
  offlineQueueCount: number;
  onToggleOnline: () => void;
  onNavigate: (route: AppRoute) => void;
  onSignOut: () => void;
  onResetDemo: () => void;
  children: React.ReactNode;
}

export function StudentShell({
  activeTab,
  hideBottomNav = false,
  hideMenuButton = false,
  user,
  isOnline,
  unreadAlertCount,
  offlineQueueCount,
  onToggleOnline,
  onNavigate,
  onSignOut,
  onResetDemo,
  children,
}: StudentShellProps) {
  const [menuOpen, setMenuOpen] = useState(false);

  const navAndClose = (route: AppRoute) => {
    setMenuOpen(false);
    onNavigate(route);
  };

  return (
    <div className="bg-light-background text-light-on-surface font-body min-h-screen flex flex-col justify-between">
      <div className="flex flex-col flex-1 w-full">
        <header className="sticky top-0 z-20 bg-light-surface-container-lowest border-b border-light-outline-variant w-full">
          <div className="max-w-2xl mx-auto px-gutter-lg py-gutter-md flex items-center justify-between gap-gutter-sm">
            <button
              type="button"
              onClick={() => onNavigate({ screen: 'dashboard' })}
              className="flex items-center gap-gutter-sm cursor-pointer text-left"
            >
              <div className="w-8 h-8 rounded bg-light-primary text-light-on-primary flex items-center justify-center shrink-0">
                <Icon name="shield_with_heart" className="text-title-md" />
              </div>
              <span className="font-headline text-title-md text-light-on-surface">SURAKSHA NET</span>
            </button>
            <div className="flex items-center gap-gutter-xs">
              <ConnectivityPill isOnline={isOnline} onToggle={onToggleOnline} />
              {!hideMenuButton && (
                <button
                  type="button"
                  onClick={() => setMenuOpen(true)}
                  aria-label="Open menu"
                  className="min-w-[44px] min-h-[44px] inline-flex items-center justify-center rounded border border-light-outline-variant text-light-on-surface hover:bg-light-surface-container transition-colors duration-state-change cursor-pointer"
                >
                  <Icon name="menu" className="text-title-lg" />
                </button>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 w-full max-w-2xl mx-auto px-gutter-lg py-gutter-lg flex flex-col gap-gutter-lg">
          {children}
        </main>
      </div>

      <div className="w-full">
        {!hideBottomNav && (
          <nav
            aria-label="Student navigation"
            className="sticky bottom-0 z-20 bg-light-surface-container-lowest border-t border-light-outline-variant w-full"
          >
            <div className="max-w-2xl mx-auto grid grid-cols-4">
              <button
                type="button"
                onClick={() => onNavigate({ screen: 'dashboard' })}
                className={`min-h-[56px] flex flex-col items-center justify-center gap-gutter-xs cursor-pointer transition-colors duration-state-change ${
                  activeTab === 'home'
                    ? 'text-light-primary border-t-2 border-light-primary'
                    : 'text-light-on-surface-variant hover:text-light-on-surface'
                }`}
              >
                <Icon name="home" className="text-title-lg" />
                <span className="text-label-sm">Home</span>
              </button>
              <button
                type="button"
                onClick={() => onNavigate({ screen: 'reports' })}
                className={`min-h-[56px] flex flex-col items-center justify-center gap-gutter-xs cursor-pointer transition-colors duration-state-change relative ${
                  activeTab === 'reports'
                    ? 'text-light-primary border-t-2 border-light-primary'
                    : 'text-light-on-surface-variant hover:text-light-on-surface'
                }`}
              >
                <Icon name="assignment" className="text-title-lg" />
                <span className="text-label-sm">Reports</span>
              </button>
              <button
                type="button"
                onClick={() => onNavigate({ screen: 'alerts' })}
                className={`min-h-[56px] flex flex-col items-center justify-center gap-gutter-xs cursor-pointer transition-colors duration-state-change relative ${
                  activeTab === 'alerts'
                    ? 'text-light-primary border-t-2 border-light-primary'
                    : 'text-light-on-surface-variant hover:text-light-on-surface'
                }`}
              >
                <span className="relative inline-flex">
                  <Icon name="notifications" className="text-title-lg" />
                  {unreadAlertCount > 0 && (
                    <span className="absolute -top-1 -right-1.5 w-2 h-2 rounded-full bg-emergency" />
                  )}
                </span>
                <span className="text-label-sm">Alerts</span>
              </button>
              <button
                type="button"
                onClick={() => onNavigate({ screen: 'contacts' })}
                className={`min-h-[56px] flex flex-col items-center justify-center gap-gutter-xs cursor-pointer transition-colors duration-state-change ${
                  activeTab === 'contacts'
                    ? 'text-light-primary border-t-2 border-light-primary'
                    : 'text-light-on-surface-variant hover:text-light-on-surface'
                }`}
              >
                <Icon name="call" className="text-title-lg" />
                <span className="text-label-sm">Contacts</span>
              </button>
            </div>
          </nav>
        )}

        <AppFooter variant="light-low" />
      </div>

      {/* Slide-over Navigation Drawer */}
      {menuOpen && (
        <div className="fixed inset-0 z-50 flex justify-end" role="dialog" aria-modal="true" aria-label="Portal menu">
          <button
            type="button"
            aria-label="Close menu backdrop"
            onClick={() => setMenuOpen(false)}
            className="fixed inset-0 bg-dark-background/50 cursor-pointer"
          />
          <aside className="relative z-10 w-full max-w-xs bg-light-surface-container-lowest h-full border-l border-light-outline-variant shadow-xl flex flex-col justify-between overflow-y-auto">
            <div className="flex flex-col">
              <div className="px-gutter-lg py-gutter-md border-b border-light-outline-variant flex items-center justify-between">
                <div className="flex items-center gap-gutter-sm">
                  <div className="w-9 h-9 rounded bg-light-primary text-light-on-primary flex items-center justify-center">
                    <Icon name={user.icon} className="text-title-md" />
                  </div>
                  <div className="flex flex-col">
                    <span className="text-label-lg text-light-on-surface">{user.name}</span>
                    <span className="text-body-sm text-light-on-surface-variant">
                      {user.roleLabel} · {user.zone}
                    </span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setMenuOpen(false)}
                  aria-label="Close menu"
                  className="min-w-[44px] min-h-[44px] inline-flex items-center justify-center rounded text-light-on-surface-variant hover:bg-light-surface-container cursor-pointer"
                >
                  <Icon name="close" className="text-title-lg" />
                </button>
              </div>

              <div className="p-gutter-md flex flex-col gap-gutter-xs border-b border-light-outline-variant">
                <span className="px-gutter-sm py-gutter-xs text-label-sm uppercase tracking-wide text-light-on-surface-variant">
                  Connectivity & Sync
                </span>
                <button
                  type="button"
                  onClick={onToggleOnline}
                  className="min-h-[44px] px-gutter-sm py-gutter-sm rounded hover:bg-light-surface-container flex items-center justify-between text-left cursor-pointer"
                >
                  <span className="flex items-center gap-gutter-sm text-body-md text-light-on-surface">
                    <Icon name={isOnline ? 'wifi' : 'wifi_off'} className="text-title-md text-light-on-surface-variant" />
                    Simulate {isOnline ? 'Offline' : 'Online'}
                  </span>
                  <ConnectivityPill isOnline={isOnline} />
                </button>
                <button
                  type="button"
                  onClick={() => navAndClose({ screen: 'offline-queue' })}
                  className="min-h-[44px] px-gutter-sm py-gutter-sm rounded hover:bg-light-surface-container flex items-center justify-between text-left cursor-pointer"
                >
                  <span className="flex items-center gap-gutter-sm text-body-md text-light-on-surface">
                    <Icon name="cloud_sync" className="text-title-md text-light-on-surface-variant" />
                    Offline Pending Queue
                  </span>
                  <span className="px-gutter-sm py-gutter-xs rounded-full bg-warning-tint text-on-warning-tint text-label-sm tabular-nums">
                    {offlineQueueCount}
                  </span>
                </button>
                <button
                  type="button"
                  onClick={() => navAndClose({ screen: 'offline' })}
                  className="min-h-[44px] px-gutter-sm py-gutter-sm rounded hover:bg-light-surface-container flex items-center gap-gutter-sm text-body-md text-light-on-surface text-left cursor-pointer"
                >
                  <Icon name="cloud_off" className="text-title-md text-light-on-surface-variant" />
                  Offline Status Screen
                </button>
              </div>

              <div className="p-gutter-md flex flex-col gap-gutter-xs border-b border-light-outline-variant">
                <span className="px-gutter-sm py-gutter-xs text-label-sm uppercase tracking-wide text-light-on-surface-variant">
                  Quick Portal Views
                </span>
                <button
                  type="button"
                  onClick={() => navAndClose({ screen: 'report' })}
                  className="min-h-[44px] px-gutter-sm py-gutter-sm rounded hover:bg-emergency-tint/60 flex items-center gap-gutter-sm text-label-lg text-emergency text-left cursor-pointer"
                >
                  <Icon name="e911_emergency" className="text-title-md" />
                  Report Emergency
                </button>
                <button
                  type="button"
                  onClick={() =>
                    navAndClose(
                      user.role === 'admin' || user.role === 'responder'
                        ? { screen: 'reports' }
                        : { screen: 'access-denied', attemptedRoute: '/admin/console' }
                    )
                  }
                  className="min-h-[44px] px-gutter-sm py-gutter-sm rounded hover:bg-light-surface-container flex items-center justify-between text-left cursor-pointer"
                >
                  <span className="flex items-center gap-gutter-sm text-body-md text-light-on-surface">
                    <Icon name="admin_panel_settings" className="text-title-md text-light-on-surface-variant" />
                    Admin / Responder Console
                  </span>
                  {user.role !== 'admin' && user.role !== 'responder' && (
                    <Icon name="lock" className="text-body-md text-security" />
                  )}
                </button>
              </div>
            </div>

            <div className="p-gutter-md border-t border-light-outline-variant flex flex-col gap-gutter-sm bg-light-surface-container-low">
              <button
                type="button"
                onClick={() => {
                  setMenuOpen(false);
                  onResetDemo();
                }}
                className="min-h-[40px] w-full px-gutter-md rounded border border-light-outline-variant bg-light-surface-container-lowest text-label-md text-light-on-surface hover:bg-light-surface-container transition-colors duration-state-change flex items-center justify-center gap-gutter-xs cursor-pointer"
              >
                <Icon name="restart_alt" className="text-body-lg" />
                Reset Demo Data
              </button>
              <button
                type="button"
                onClick={() => {
                  setMenuOpen(false);
                  onSignOut();
                }}
                className="min-h-[44px] w-full px-gutter-md rounded bg-light-primary text-light-on-primary hover:bg-light-secondary transition-colors duration-state-change flex items-center justify-center gap-gutter-xs cursor-pointer"
              >
                <Icon name="logout" className="text-title-md" />
                <span className="text-label-lg">Switch Account / Sign Out</span>
              </button>
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}
