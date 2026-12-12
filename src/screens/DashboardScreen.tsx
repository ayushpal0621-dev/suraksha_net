import { useState } from 'react';
import { Icon } from '../components/Icon';
import { InteractiveCampusMap } from '../components/InteractiveCampusMap';
import { StudentShell } from '../components/Shell';
import {
  ALERT_STYLE_META,
  VERIFIED_CONTACTS,
} from '../data/campusData';
import { AlertItem, AppRoute, DemoUser, IncidentReport, ZoneId } from '../types';

interface DashboardScreenProps {
  user: DemoUser;
  isOnline: boolean;
  reports: IncidentReport[];
  alerts: AlertItem[];
  offlineQueueCount: number;
  onToggleOnline: () => void;
  onNavigate: (route: AppRoute) => void;
  onOpenAlert: (alertId: string) => void;
  onSignOut: () => void;
  onResetDemo: () => void;
}

export function DashboardScreen({
  user,
  isOnline,
  reports,
  alerts,
  offlineQueueCount,
  onToggleOnline,
  onNavigate,
  onOpenAlert,
  onSignOut,
  onResetDemo,
}: DashboardScreenProps) {
  const [selectedZoneId, setSelectedZoneId] = useState<ZoneId | null>(null);

  const activeReportsCount = reports.filter((r) => r.status !== 'resolved').length;
  const unreadAlertCount = alerts.filter((a) => a.unread).length;

  // Determine highlighted active alert zone on the campus map (default Block B)
  const activeFireOrEmergency = alerts.find(
    (a) => (a.category === 'fire' || a.category === 'sos' || a.category === 'medical') && a.zoneId
  );
  const alertZoneId: ZoneId = activeFireOrEmergency?.zoneId ?? 'block-b';
  const dashboardAlerts = alerts.slice(0, 2);

  return (
    <StudentShell
      activeTab="home"
      user={user}
      isOnline={isOnline}
      unreadAlertCount={unreadAlertCount}
      offlineQueueCount={offlineQueueCount}
      onToggleOnline={onToggleOnline}
      onNavigate={onNavigate}
      onSignOut={onSignOut}
      onResetDemo={onResetDemo}
    >
      {/* Greeting */}
      <section className="flex flex-col gap-gutter-xs">
        <span className="text-label-md text-light-on-surface-variant">
          {user.roleLabel} · {user.zone}
        </span>
        <h1 className="font-headline text-headline-lg text-light-on-surface">
          Hello, {user.name}
        </h1>
      </section>

      {/* Offline Queue Inline Notice when disconnected */}
      {!isOnline && (
        <button
          type="button"
          onClick={() => onNavigate({ screen: 'offline-queue' })}
          className="w-full p-gutter-md rounded-md bg-warning-tint border border-warning text-on-warning-tint flex items-center justify-between gap-gutter-sm text-left cursor-pointer hover:opacity-95 transition-opacity duration-state-change"
        >
          <div className="flex items-center gap-gutter-sm">
            <Icon name="wifi_off" className="text-title-md shrink-0" />
            <span className="text-body-sm">
              <strong>Offline mode active.</strong> {offlineQueueCount} report
              {offlineQueueCount === 1 ? '' : 's'} queued locally awaiting sync.
            </span>
          </div>
          <span className="text-label-sm shrink-0 underline">Queue</span>
        </button>
      )}

      {/* Immediate Primary Emergency CTA */}
      <button
        type="button"
        onClick={() => onNavigate({ screen: 'report' })}
        className="w-full min-h-[60px] px-gutter-xl py-gutter-lg rounded-md bg-emergency text-on-emergency shadow-sm flex items-center justify-between gap-gutter-md hover:opacity-95 transition-opacity duration-state-change text-left cursor-pointer"
      >
        <div className="flex items-center gap-gutter-md">
          <Icon name="e911_emergency" className="text-display-lg-mobile shrink-0" />
          <div className="flex flex-col">
            <span className="font-headline text-title-lg">Report Emergency</span>
            <span className="text-body-sm text-on-emergency">
              Fire, Medical, Security, SOS or Confidential
            </span>
          </div>
        </div>
        <Icon name="arrow_forward" className="text-headline-md shrink-0" />
      </button>

      {/* Quick Shortcuts: Contacts & My Reports Summary */}
      <section className="grid grid-cols-2 gap-gutter-md">
        <button
          type="button"
          onClick={() => onNavigate({ screen: 'contacts' })}
          className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-xs hover:border-light-primary transition-colors duration-state-change text-left cursor-pointer"
        >
          <div className="flex items-center justify-between w-full">
            <Icon name="call" className="text-resolved text-title-lg" />
            <span className="text-label-sm text-on-resolved-tint bg-resolved-tint px-gutter-sm py-gutter-xs rounded-full tabular-nums">
              {VERIFIED_CONTACTS.length} Verified
            </span>
          </div>
          <span className="text-title-md text-light-on-surface pt-gutter-xs">
            Emergency Contacts
          </span>
          <span className="text-body-sm text-light-on-surface-variant">
            Tap-to-call campus desks
          </span>
        </button>

        <button
          type="button"
          onClick={() => onNavigate({ screen: 'reports' })}
          className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-xs hover:border-light-primary transition-colors duration-state-change text-left cursor-pointer"
        >
          <div className="flex items-center justify-between w-full">
            <Icon name="assignment" className="text-light-primary text-title-lg" />
            <span className="text-label-sm text-on-warning-tint bg-warning-tint px-gutter-sm py-gutter-xs rounded-full tabular-nums">
              {activeReportsCount} Active
            </span>
          </div>
          <span className="text-title-md text-light-on-surface pt-gutter-xs">My Reports</span>
          <span className="text-body-sm text-light-on-surface-variant tabular-nums">
            {reports.length} total submitted
          </span>
        </button>
      </section>

      <InteractiveCampusMap
        alertZoneId={alertZoneId}
        selectedZoneId={selectedZoneId}
        onSelectZone={setSelectedZoneId}
      />

      {/* Relevant Alerts & Recent Activity */}
      <section className="flex flex-col gap-gutter-sm">
        <div className="flex items-center justify-between">
          <h2 className="text-title-md text-light-on-surface">Relevant Zone Alerts</h2>
          <button
            type="button"
            onClick={() => onNavigate({ screen: 'alerts' })}
            className="text-label-md text-light-primary hover:underline cursor-pointer"
          >
            View All
          </button>
        </div>

        {dashboardAlerts.map((alert) => {
          const style = ALERT_STYLE_META[alert.category];
          return (
            <button
              key={alert.id}
              type="button"
              onClick={() => onOpenAlert(alert.id)}
              className="w-full text-left bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex flex-col gap-gutter-xs hover:border-light-primary transition-colors duration-state-change cursor-pointer"
            >
              <div className="flex items-center justify-between gap-gutter-sm w-full">
                <span
                  className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full ${style.pillClass}`}
                >
                  <Icon name={style.icon} className="text-body-sm" />
                  <span className="text-label-sm">{alert.badgeLabel}</span>
                </span>
                <span className="text-body-sm text-light-on-surface-variant tabular-nums">
                  {alert.dashboardTimeLabel ?? alert.timeLabel}
                </span>
              </div>
              <h3 className="text-title-md text-light-on-surface">
                {alert.dashboardTitle ?? alert.title}
              </h3>
              <p className="text-body-sm text-light-on-surface-variant">
                {alert.dashboardSummary ?? alert.summary}
              </p>
            </button>
          );
        })}
      </section>
    </StudentShell>
  );
}
