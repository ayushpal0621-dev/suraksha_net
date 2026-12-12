import { useMemo, useState } from 'react';
import { Icon } from '../components/Icon';
import { StudentShell } from '../components/Shell';
import { ALERT_STYLE_META } from '../data/campusData';
import { AlertItem, AppRoute, DemoUser } from '../types';

interface AlertsScreenProps {
  user: DemoUser;
  isOnline: boolean;
  alerts: AlertItem[];
  offlineQueueCount: number;
  onToggleOnline: () => void;
  onNavigate: (route: AppRoute) => void;
  onOpenAlert: (alertId: string) => void;
  onSignOut: () => void;
  onResetDemo: () => void;
}

type AlertFilter = 'all' | 'fire' | 'medical' | 'announcement';

const FILTER_OPTIONS: { id: AlertFilter; label: string }[] = [
  { id: 'all', label: 'All' },
  { id: 'fire', label: 'Fire' },
  { id: 'medical', label: 'Medical' },
  { id: 'announcement', label: 'Announcements' },
];

export function AlertsScreen({
  user,
  isOnline,
  alerts,
  offlineQueueCount,
  onToggleOnline,
  onNavigate,
  onOpenAlert,
  onSignOut,
  onResetDemo,
}: AlertsScreenProps) {
  const [activeFilter, setActiveFilter] = useState<AlertFilter>('all');

  const unreadCount = alerts.filter((a) => a.unread).length;

  const filteredAlerts = useMemo(() => {
    if (activeFilter === 'all') return alerts;
    return alerts.filter((a) => a.category === activeFilter);
  }, [alerts, activeFilter]);

  return (
    <StudentShell
      activeTab="alerts"
      user={user}
      isOnline={isOnline}
      unreadAlertCount={unreadCount}
      offlineQueueCount={offlineQueueCount}
      onToggleOnline={onToggleOnline}
      onNavigate={onNavigate}
      onSignOut={onSignOut}
      onResetDemo={onResetDemo}
    >
      <div className="flex flex-col gap-gutter-md">
        <div className="flex items-center justify-between gap-gutter-sm">
          <h1 className="font-headline text-headline-lg text-light-on-surface">Zone Alerts</h1>
          <span
            className={`inline-flex items-center justify-center px-gutter-sm py-gutter-xs rounded-full tabular-nums ${
              unreadCount > 0
                ? 'bg-light-primary text-light-on-primary'
                : 'bg-resolved-tint text-on-resolved-tint'
            }`}
          >
            <span className="text-label-sm">
              {unreadCount > 0 ? `${unreadCount} Unread` : 'All Read'}
            </span>
          </span>
        </div>

        {/* Category Filters */}
        <div className="flex flex-wrap gap-gutter-xs">
          {FILTER_OPTIONS.map((opt) => {
            const active = activeFilter === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => setActiveFilter(opt.id)}
                className={`min-h-[36px] px-gutter-md rounded-full transition-colors duration-state-change cursor-pointer ${
                  active
                    ? 'bg-light-primary text-light-on-primary'
                    : 'border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface hover:border-light-outline'
                }`}
              >
                <span className="text-label-sm">{opt.label}</span>
              </button>
            );
          })}
        </div>

        {/* Alerts & Announcements */}
        {filteredAlerts.length === 0 ? (
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-xl text-center flex flex-col items-center gap-gutter-sm">
            <Icon
              name="notifications_off"
              className="text-headline-lg text-light-on-surface-variant"
            />
            <h2 className="text-title-md text-light-on-surface">No alerts in this category</h2>
            <p className="text-body-sm text-light-on-surface-variant">
              There are currently no campus alerts matching the selected filter.
            </p>
            <button
              type="button"
              onClick={() => setActiveFilter('all')}
              className="mt-gutter-xs min-h-[40px] px-gutter-lg rounded bg-light-primary text-light-on-primary text-label-md cursor-pointer"
            >
              Show All Alerts
            </button>
          </section>
        ) : (
          <section className="flex flex-col gap-gutter-md">
            {filteredAlerts.map((alert) => {
              const style = ALERT_STYLE_META[alert.category];
              const cardSurface = alert.unread
                ? `bg-light-surface-container-lowest ${style.borderUnreadClass} shadow-sm`
                : 'bg-light-surface-container-low border border-light-outline-variant';

              return (
                <button
                  key={alert.id}
                  type="button"
                  onClick={() => onOpenAlert(alert.id)}
                  className={`w-full text-left rounded-md p-gutter-md flex flex-col gap-gutter-xs hover:border-light-primary transition-colors duration-state-change cursor-pointer ${cardSurface}`}
                >
                  <div className="flex items-center justify-between gap-gutter-sm w-full">
                    <span
                      className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full ${style.pillClass}`}
                    >
                      <Icon name={style.icon} className="text-body-sm" />
                      <span className="text-label-sm">{alert.badgeLabel}</span>
                    </span>
                    {alert.unread ? (
                      <span className={`text-label-sm tabular-nums ${style.unreadTextClass}`}>
                        Unread · {alert.timeLabel}
                      </span>
                    ) : (
                      <span className="text-body-sm text-light-on-surface-variant tabular-nums">
                        Read · {alert.timeLabel}
                      </span>
                    )}
                  </div>
                  <h2 className="text-title-md text-light-on-surface">{alert.title}</h2>
                  <p className="text-body-sm text-light-on-surface-variant">{alert.summary}</p>
                </button>
              );
            })}
          </section>
        )}
      </div>
    </StudentShell>
  );
}
