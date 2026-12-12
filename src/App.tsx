import { useCallback, useEffect, useRef, useState } from 'react';
import { Icon } from './components/Icon';
import {
  CATEGORY_META,
  DEMO_USERS,
  formatShortDateTime,
  generateIdempotencyKey,
  getZoneById,
  INITIAL_ALERTS,
  INITIAL_OFFLINE_QUEUE,
  INITIAL_REPORTS,
  STATUS_META,
} from './data/campusData';
import { AccessDeniedScreen } from './screens/AccessDeniedScreen';
import { AlertDetailScreen } from './screens/AlertDetailScreen';
import { AlertsScreen } from './screens/AlertsScreen';
import { DashboardScreen } from './screens/DashboardScreen';
import { EmergencyContactsScreen } from './screens/EmergencyContactsScreen';
import { LoginScreen } from './screens/LoginScreen';
import { MyReportDetailScreen } from './screens/MyReportDetailScreen';
import { MyReportsScreen } from './screens/MyReportsScreen';
import { OfflinePendingScreen } from './screens/OfflinePendingScreen';
import { OfflineScreen } from './screens/OfflineScreen';
import { ReportConfirmationScreen } from './screens/ReportConfirmationScreen';
import { ReportEmergencyScreen } from './screens/ReportEmergencyScreen';
import {
  AlertCategory,
  AlertItem,
  AppRoute,
  DemoUser,
  EmergencyCategory,
  IncidentReport,
  OfflineQueuedReport,
  ReportStatus,
  ZoneId,
} from './types';

const STORAGE_KEYS = {
  user: 'suraksha_net_user_v1',
  reports: 'suraksha_net_reports_v1',
  alerts: 'suraksha_net_alerts_v1',
  queue: 'suraksha_net_offline_queue_v1',
  seq: 'suraksha_net_report_seq_v1',
} as const;

function readStorage<T>(key: string, fallback: T): T {
  try {
    const raw = window.localStorage.getItem(key);
    if (!raw) return fallback;
    return JSON.parse(raw) as T;
  } catch {
    return fallback;
  }
}

function writeStorage<T>(key: string, value: T): void {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Ignore storage quota / privacy errors in sandboxed iframes
  }
}

function routeToHash(route: AppRoute): string {
  switch (route.screen) {
    case 'login':
      return '#/login';
    case 'access-denied':
      return '#/access-denied';
    case 'offline':
      return '#/offline';
    case 'dashboard':
      return '#/dashboard';
    case 'report':
      return '#/report';
    case 'report-confirmation':
      return `#/report/confirmation/${encodeURIComponent(route.reportId)}`;
    case 'reports':
      return '#/reports';
    case 'report-detail':
      return `#/reports/${encodeURIComponent(route.reportId)}`;
    case 'alerts':
      return '#/alerts';
    case 'alert-detail':
      return `#/alerts/${encodeURIComponent(route.alertId)}`;
    case 'contacts':
      return '#/contacts';
    case 'offline-queue':
      return '#/offline-queue';
  }
}

function parseHash(rawHash: string, hasUser: boolean): AppRoute {
  const cleaned = rawHash.replace(/^#/, '').trim();
  if (!cleaned || cleaned === '/') {
    return hasUser ? { screen: 'dashboard' } : { screen: 'login' };
  }
  const normalized = cleaned.startsWith('/') ? cleaned : `/${cleaned}`;

  if (normalized === '/login') return { screen: 'login' };
  if (normalized === '/access-denied') return { screen: 'access-denied' };
  if (normalized === '/offline') return { screen: 'offline' };
  if (normalized === '/dashboard') return { screen: 'dashboard' };
  if (normalized === '/report') return { screen: 'report' };
  if (normalized === '/reports') return { screen: 'reports' };
  if (normalized === '/alerts') return { screen: 'alerts' };
  if (normalized === '/contacts') return { screen: 'contacts' };
  if (normalized === '/offline-queue') return { screen: 'offline-queue' };

  if (normalized.startsWith('/admin') || normalized.startsWith('/responder')) {
    return { screen: 'access-denied', attemptedRoute: normalized };
  }

  const confirmMatch = normalized.match(/^\/report\/confirmation\/([^/]+)$/);
  if (confirmMatch) {
    return { screen: 'report-confirmation', reportId: decodeURIComponent(confirmMatch[1]) };
  }

  const reportMatch = normalized.match(/^\/reports\/([^/]+)$/);
  if (reportMatch) {
    return { screen: 'report-detail', reportId: decodeURIComponent(reportMatch[1]) };
  }

  const alertMatch = normalized.match(/^\/alerts\/([^/]+)$/);
  if (alertMatch) {
    return { screen: 'alert-detail', alertId: decodeURIComponent(alertMatch[1]) };
  }

  return hasUser ? { screen: 'dashboard' } : { screen: 'login' };
}

interface ToastState {
  message: string;
  tone: 'neutral' | 'success' | 'warning';
}

function buildReportTitle(category: EmergencyCategory, zoneId: ZoneId, description?: string): string {
  const catMeta = CATEGORY_META[category];
  const zone = getZoneById(zoneId);
  if (description && description.trim().length > 0) {
    const firstLine = description.trim().split('\n')[0];
    return firstLine.length > 54 ? `${firstLine.slice(0, 51).trim()}...` : firstLine;
  }
  return `${catMeta.defaultTitle} — ${zone.shortName}`;
}

function buildConfirmedReport(params: {
  id: string;
  category: EmergencyCategory;
  zoneId: ZoneId;
  title: string;
  description?: string;
  photoDataUrl?: string;
  photoName?: string;
  idempotencyKey?: string;
}): IncidentReport {
  const catMeta = CATEGORY_META[params.category];
  const zone = getZoneById(params.zoneId);
  const adjacentNames = zone.adjacentIds.map((id) => getZoneById(id).shortName).join(', ');
  const stamp = formatShortDateTime(new Date());

  return {
    id: params.id,
    title: params.title,
    category: params.category,
    severity: catMeta.severity,
    zoneId: params.zoneId,
    zoneLabel: zone.fullName,
    description: params.description || undefined,
    photoDataUrl: params.photoDataUrl,
    photoName: params.photoName,
    status: 'alerting',
    submittedAt: stamp.full,
    createdAtMs: Date.now(),
    idempotencyKey: params.idempotencyKey,
    timeline: [
      {
        id: `tl-${params.id}-2`,
        status: 'alerting',
        label: 'Alerting',
        description:
          params.category === 'confidential'
            ? 'Routed privately to Campus Admin and designated safety officers.'
            : `Routed to ${zone.shortName} and adjacent zones (${adjacentNames}).`,
        time: stamp.time,
      },
      {
        id: `tl-${params.id}-1`,
        status: 'reported',
        label: 'Reported',
        description: `Report received and assigned reference ${params.id}.`,
        time: stamp.time,
      },
    ],
  };
}

function buildZoneAlertFromReport(report: IncidentReport): AlertItem | null {
  if (report.category === 'confidential') return null;
  const catMeta = CATEGORY_META[report.category];
  const zone = getZoneById(report.zoneId);
  const adjacentTags = zone.adjacentIds.map((id) => `${getZoneById(id).shortName} (Adjacent)`);
  const timeOnly = report.submittedAt.split(', ')[1] ?? report.submittedAt;

  return {
    id: `alt-${report.id.toLowerCase()}`,
    category: report.category as AlertCategory,
    badgeLabel: `${catMeta.label} · ${zone.shortName}`,
    detailBadgeLabel: `${catMeta.label} Advisory`,
    statusBadge: 'Active',
    title: report.title,
    summary:
      report.description ||
      `Reported in ${zone.shortName}. Responders have been notified and are reviewing.`,
    dashboardSummary: `Status: Alerting · Routed to ${zone.shortName} responders.`,
    fullBody:
      report.description ||
      `A ${catMeta.label.toLowerCase()} incident has been reported in ${zone.fullName}. Nearby responders have been alerted.`,
    timeLabel: timeOnly,
    dashboardTimeLabel: timeOnly,
    timestampMono: report.submittedAt,
    unread: true,
    zoneId: report.zoneId,
    affectedZones: [zone.shortName, ...adjacentTags],
    instructions: [
      `Follow guidance from campus responders near ${zone.shortName}.`,
      'Keep corridors and access paths clear for response personnel.',
      'For immediate life-safety threats, contact official emergency services directly.',
    ],
  };
}

const SCREEN_TITLES: Record<AppRoute['screen'], string> = {
  login: 'Login — SURAKSHA NET',
  'access-denied': 'Access Denied — SURAKSHA NET',
  offline: 'Offline — SURAKSHA NET',
  dashboard: 'Student Dashboard — SURAKSHA NET',
  report: 'Report Emergency — SURAKSHA NET',
  'report-confirmation': 'Report Confirmation — SURAKSHA NET',
  reports: 'My Reports — SURAKSHA NET',
  'report-detail': 'Report Timeline — SURAKSHA NET',
  alerts: 'Zone Alerts — SURAKSHA NET',
  'alert-detail': 'Alert Advisory — SURAKSHA NET',
  contacts: 'Verified Contacts — SURAKSHA NET',
  'offline-queue': 'Offline Pending Queue — SURAKSHA NET',
};

export default function App() {
  const [user, setUser] = useState<DemoUser | null>(() =>
    readStorage<DemoUser | null>(STORAGE_KEYS.user, null)
  );
  const [reports, setReports] = useState<IncidentReport[]>(() =>
    readStorage<IncidentReport[]>(STORAGE_KEYS.reports, INITIAL_REPORTS)
  );
  const [alerts, setAlerts] = useState<AlertItem[]>(() =>
    readStorage<AlertItem[]>(STORAGE_KEYS.alerts, INITIAL_ALERTS)
  );
  const [offlineQueue, setOfflineQueue] = useState<OfflineQueuedReport[]>(() =>
    readStorage<OfflineQueuedReport[]>(STORAGE_KEYS.queue, INITIAL_OFFLINE_QUEUE)
  );
  const [nextSeq, setNextSeq] = useState<number>(() => readStorage<number>(STORAGE_KEYS.seq, 420));
  const [isOnline, setIsOnline] = useState<boolean>(() =>
    typeof navigator !== 'undefined' ? navigator.onLine : true
  );
  const [route, setRoute] = useState<AppRoute>(() =>
    parseHash(window.location.hash, Boolean(readStorage<DemoUser | null>(STORAGE_KEYS.user, null)))
  );
  const [toast, setToast] = useState<ToastState | null>(null);

  const toastTimerRef = useRef<number | null>(null);
  const nextSeqRef = useRef(nextSeq);
  nextSeqRef.current = nextSeq;
  const isOnlineRef = useRef(isOnline);
  isOnlineRef.current = isOnline;
  const queueRef = useRef(offlineQueue);
  queueRef.current = offlineQueue;
  const reportsRef = useRef(reports);
  reportsRef.current = reports;

  const showToast = useCallback((message: string, tone: ToastState['tone'] = 'neutral') => {
    setToast({ message, tone });
    if (toastTimerRef.current !== null) {
      window.clearTimeout(toastTimerRef.current);
    }
    toastTimerRef.current = window.setTimeout(() => {
      setToast(null);
      toastTimerRef.current = null;
    }, 3200);
  }, []);

  const navigate = useCallback((next: AppRoute) => {
    const targetHash = routeToHash(next);
    if (window.location.hash !== targetHash) {
      window.location.hash = targetHash;
    }
    setRoute(next);
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, []);

  useEffect(() => {
    writeStorage(STORAGE_KEYS.user, user);
  }, [user]);

  useEffect(() => {
    writeStorage(STORAGE_KEYS.reports, reports);
  }, [reports]);

  useEffect(() => {
    writeStorage(STORAGE_KEYS.alerts, alerts);
  }, [alerts]);

  useEffect(() => {
    writeStorage(STORAGE_KEYS.queue, offlineQueue);
  }, [offlineQueue]);

  useEffect(() => {
    writeStorage(STORAGE_KEYS.seq, nextSeq);
  }, [nextSeq]);

  useEffect(() => {
    document.title = SCREEN_TITLES[route.screen];
  }, [route.screen]);

  useEffect(() => {
    const handleHashChange = () => {
      setRoute(parseHash(window.location.hash, Boolean(user)));
    };
    window.addEventListener('hashchange', handleHashChange);
    return () => window.removeEventListener('hashchange', handleHashChange);
  }, [user]);

  useEffect(() => {
    if (
      (route.screen === 'report-detail' || route.screen === 'report-confirmation') &&
      !reports.some((report) => report.id === route.reportId)
    ) {
      navigate({ screen: 'reports' });
    }
    if (route.screen === 'alert-detail' && !alerts.some((alert) => alert.id === route.alertId)) {
      navigate({ screen: 'alerts' });
    }
  }, [alerts, navigate, reports, route]);

  useEffect(() => {
    const handleOnline = () => {
      setIsOnline(true);
      showToast('Connection restored. Ready to sync queued reports.', 'success');
    };
    const handleOffline = () => {
      setIsOnline(false);
      showToast('You are offline. New reports will be queued locally.', 'warning');
    };
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, [showToast]);

  const allocateIncidentId = useCallback(() => {
    const current = nextSeqRef.current;
    nextSeqRef.current = current + 1;
    setNextSeq(current + 1);
    return `INC-2026-${String(current).padStart(4, '0')}`;
  }, []);

  const handleLogin = useCallback(
    (loggedInUser: DemoUser) => {
      setUser(loggedInUser);
      navigate({ screen: 'dashboard' });
    },
    [navigate]
  );

  const handleSignOut = useCallback(() => {
    setUser(null);
    navigate({ screen: 'login' });
  }, [navigate]);

  const handleToggleOnline = useCallback(() => {
    setIsOnline((prev) => {
      const next = !prev;
      showToast(
        next
          ? 'Simulated connection: Online'
          : 'Simulated connection: Offline — submissions queue locally',
        next ? 'success' : 'warning'
      );
      return next;
    });
  }, [showToast]);

  const handleSubmitReport = useCallback(
    (payload: {
      category: EmergencyCategory;
      zoneId: ZoneId;
      description: string;
      photoDataUrl?: string;
      photoName?: string;
    }) => {
      const title = buildReportTitle(payload.category, payload.zoneId, payload.description);

      if (!isOnlineRef.current) {
        const key = generateIdempotencyKey();
        const stamp = formatShortDateTime(new Date());
        const queued: OfflineQueuedReport = {
          idempotencyKey: key,
          title,
          category: payload.category,
          zoneId: payload.zoneId,
          description: payload.description || undefined,
          photoDataUrl: payload.photoDataUrl,
          photoName: payload.photoName,
          status: 'saved_locally',
          lastAttempt: stamp.full,
          statusNote: 'Waiting to sync',
        };
        setOfflineQueue((prev) => [queued, ...prev]);
        showToast('Offline: saved locally to Pending Queue (not yet sent).', 'warning');
        navigate({ screen: 'offline-queue' });
        return;
      }

      const id = allocateIncidentId();
      const confirmed = buildConfirmedReport({
        id,
        category: payload.category,
        zoneId: payload.zoneId,
        title,
        description: payload.description,
        photoDataUrl: payload.photoDataUrl,
        photoName: payload.photoName,
      });

      setReports((prev) => [confirmed, ...prev]);
      const maybeAlert = buildZoneAlertFromReport(confirmed);
      if (maybeAlert) {
        setAlerts((prev) => [maybeAlert, ...prev]);
      }
      navigate({ screen: 'report-confirmation', reportId: id });
    },
    [allocateIncidentId, navigate, showToast]
  );

  const handleRetryOne = useCallback(
    async (idempotencyKey: string) => {
      setOfflineQueue((prev) =>
        prev.map((item) =>
          item.idempotencyKey === idempotencyKey
            ? { ...item, status: 'syncing', statusNote: 'Attempting delivery...' }
            : item
        )
      );

      await new Promise((resolve) => window.setTimeout(resolve, 650));
      const stamp = formatShortDateTime(new Date());

      if (!isOnlineRef.current) {
        setOfflineQueue((prev) =>
          prev.map((item) =>
            item.idempotencyKey === idempotencyKey
              ? {
                  ...item,
                  status: 'sync_failed',
                  lastAttempt: stamp.full,
                  statusNote: 'No internet connection',
                }
              : item
          )
        );
        showToast('Sync failed: still offline. Report remains saved locally.', 'warning');
        return;
      }

      const target = queueRef.current.find((item) => item.idempotencyKey === idempotencyKey);
      if (!target) return;

      const alreadyExists = reportsRef.current.some(
        (r) => r.idempotencyKey === target.idempotencyKey
      );
      if (!alreadyExists) {
        const id = allocateIncidentId();
        const confirmed = buildConfirmedReport({
          id,
          category: target.category,
          zoneId: target.zoneId,
          title: target.title,
          description: target.description,
          photoDataUrl: target.photoDataUrl,
          photoName: target.photoName,
          idempotencyKey: target.idempotencyKey,
        });
        setReports((prev) => [confirmed, ...prev]);
        showToast(`Synced as ${id} and moved to My Reports.`, 'success');
      } else {
        showToast('Duplicate prevented via idempotency key; removed from queue.', 'neutral');
      }

      setOfflineQueue((prev) => prev.filter((item) => item.idempotencyKey !== idempotencyKey));
    },
    [allocateIncidentId, showToast]
  );

  const handleRetryAll = useCallback(async (): Promise<boolean> => {
    if (queueRef.current.length === 0) return true;

    setOfflineQueue((prev) =>
      prev.map((item) => ({ ...item, status: 'syncing', statusNote: 'Attempting delivery...' }))
    );

    await new Promise((resolve) => window.setTimeout(resolve, 750));
    const stamp = formatShortDateTime(new Date());

    if (!isOnlineRef.current) {
      setOfflineQueue((prev) =>
        prev.map((item) => ({
          ...item,
          status: 'sync_failed',
          lastAttempt: stamp.full,
          statusNote: 'No internet connection',
        }))
      );
      showToast('Still offline — queued reports could not be synced yet.', 'warning');
      return false;
    }

    const existingKeys = new Set(
      reportsRef.current.map((r) => r.idempotencyKey).filter((k): k is string => Boolean(k))
    );
    const newlyConfirmed: IncidentReport[] = [];

    for (const item of queueRef.current) {
      if (existingKeys.has(item.idempotencyKey)) continue;
      const id = allocateIncidentId();
      newlyConfirmed.push(
        buildConfirmedReport({
          id,
          category: item.category,
          zoneId: item.zoneId,
          title: item.title,
          description: item.description,
          photoDataUrl: item.photoDataUrl,
          photoName: item.photoName,
          idempotencyKey: item.idempotencyKey,
        })
      );
    }

    if (newlyConfirmed.length > 0) {
      setReports((prev) => [...newlyConfirmed, ...prev]);
    }
    setOfflineQueue([]);
    showToast(
      `Synced ${newlyConfirmed.length} report${newlyConfirmed.length === 1 ? '' : 's'} to server.`,
      'success'
    );
    return true;
  }, [allocateIncidentId, showToast]);

  const handleOpenAlert = useCallback(
    (alertId: string) => {
      setAlerts((prev) => prev.map((a) => (a.id === alertId ? { ...a, unread: false } : a)));
      navigate({ screen: 'alert-detail', alertId });
    },
    [navigate]
  );

  const handleUpdateReportStatus = useCallback(
    (reportId: string, nextStatus: ReportStatus) => {
      const actor = user?.roleLabel ?? 'Responder';
      const meta = STATUS_META[nextStatus];
      const stamp = formatShortDateTime(new Date());

      const descriptions: Record<ReportStatus, string> = {
        alerting: 'Alert broadcast re-issued to assigned zone responders.',
        acknowledged: `${actor} acknowledgement recorded.`,
        in_progress: `${actor} accepted assignment and response is actively underway.`,
        resolved: `${actor} marked the incident resolved and area cleared.`,
      };

      setReports((prev) =>
        prev.map((r) => {
          if (r.id !== reportId) return r;
          return {
            ...r,
            status: nextStatus,
            timeline: [
              {
                id: `tl-${reportId}-${Date.now()}`,
                status: nextStatus,
                label: meta.label,
                description: descriptions[nextStatus],
                time: stamp.time,
              },
              ...r.timeline,
            ],
          };
        })
      );
      showToast(`Status updated to ${meta.label}.`, 'success');
    },
    [showToast, user?.roleLabel]
  );

  const handleResetDemo = useCallback(() => {
    setReports(INITIAL_REPORTS);
    setAlerts(INITIAL_ALERTS);
    setOfflineQueue(INITIAL_OFFLINE_QUEUE);
    setNextSeq(420);
    setIsOnline(true);
    showToast('Demo data restored to initial state.', 'neutral');
  }, [showToast]);

  const activeUser = user ?? DEMO_USERS[0];
  const unreadAlertCount = alerts.filter((a) => a.unread).length;

  const renderScreen = () => {
    switch (route.screen) {
      case 'login':
        return <LoginScreen onLogin={handleLogin} />;

      case 'access-denied':
        return (
          <AccessDeniedScreen
            roleLabel={activeUser.roleLabel}
            onBackToDashboard={() => navigate(user ? { screen: 'dashboard' } : { screen: 'login' })}
            onSwitchAccount={handleSignOut}
          />
        );

      case 'offline':
        return (
          <OfflineScreen
            pendingCount={offlineQueue.length}
            isOnline={isOnline}
            onRetrySync={handleRetryAll}
            onReconnect={() => {
              setIsOnline(true);
              showToast('Connection restored. Tap Retry Sync Now to deliver reports.', 'success');
            }}
            onViewQueue={() => navigate({ screen: 'offline-queue' })}
            onBackToDashboard={() => navigate({ screen: 'dashboard' })}
          />
        );

      case 'dashboard':
        return (
          <DashboardScreen
            user={activeUser}
            isOnline={isOnline}
            reports={reports}
            alerts={alerts}
            offlineQueueCount={offlineQueue.length}
            onToggleOnline={handleToggleOnline}
            onNavigate={navigate}
            onOpenAlert={handleOpenAlert}
            onSignOut={handleSignOut}
            onResetDemo={handleResetDemo}
          />
        );

      case 'report':
        return (
          <ReportEmergencyScreen
            isOnline={isOnline}
            onToggleOnline={handleToggleOnline}
            onBack={() => navigate({ screen: 'dashboard' })}
            onSubmitReport={handleSubmitReport}
          />
        );

      case 'report-confirmation': {
        const report = reports.find((r) => r.id === route.reportId) ?? reports[0];
        if (!report) {
          return <></>;
        }
        return (
          <ReportConfirmationScreen
            report={report}
            onViewTimeline={(id) => navigate({ screen: 'report-detail', reportId: id })}
            onBackToDashboard={() => navigate({ screen: 'dashboard' })}
          />
        );
      }

      case 'reports':
        return (
          <MyReportsScreen
            user={activeUser}
            isOnline={isOnline}
            reports={reports}
            unreadAlertCount={unreadAlertCount}
            offlineQueueCount={offlineQueue.length}
            onToggleOnline={handleToggleOnline}
            onNavigate={navigate}
            onSignOut={handleSignOut}
            onResetDemo={handleResetDemo}
          />
        );

      case 'report-detail': {
        const report = reports.find((r) => r.id === route.reportId);
        if (!report) {
          return <></>;
        }
        return (
          <MyReportDetailScreen
            user={activeUser}
            report={report}
            onBack={() => navigate({ screen: 'reports' })}
            onUpdateStatus={handleUpdateReportStatus}
          />
        );
      }

      case 'alerts':
        return (
          <AlertsScreen
            user={activeUser}
            isOnline={isOnline}
            alerts={alerts}
            offlineQueueCount={offlineQueue.length}
            onToggleOnline={handleToggleOnline}
            onNavigate={navigate}
            onOpenAlert={handleOpenAlert}
            onSignOut={handleSignOut}
            onResetDemo={handleResetDemo}
          />
        );

      case 'alert-detail': {
        const alert = alerts.find((a) => a.id === route.alertId);
        if (!alert) {
          return <></>;
        }
        return <AlertDetailScreen alert={alert} onBack={() => navigate({ screen: 'alerts' })} />;
      }

      case 'contacts':
        return (
          <EmergencyContactsScreen
            user={activeUser}
            isOnline={isOnline}
            unreadAlertCount={unreadAlertCount}
            offlineQueueCount={offlineQueue.length}
            onToggleOnline={handleToggleOnline}
            onNavigate={navigate}
            onSignOut={handleSignOut}
            onResetDemo={handleResetDemo}
          />
        );

      case 'offline-queue':
        return (
          <OfflinePendingScreen
            user={activeUser}
            isOnline={isOnline}
            queue={offlineQueue}
            unreadAlertCount={unreadAlertCount}
            onToggleOnline={handleToggleOnline}
            onRetryOne={handleRetryOne}
            onRetryAll={handleRetryAll}
            onNavigate={navigate}
            onSignOut={handleSignOut}
            onResetDemo={handleResetDemo}
          />
        );
    }
  };

  const toastToneClass =
    toast?.tone === 'success'
      ? 'bg-light-primary text-light-on-primary border-resolved'
      : toast?.tone === 'warning'
        ? 'bg-warning-tint text-on-warning-tint border-warning'
        : 'bg-light-primary text-light-on-primary border-dark-outline';

  return (
    <>
      {renderScreen()}
      {toast && (
        <div
          role="status"
          aria-live="polite"
          className={`fixed bottom-20 left-1/2 -translate-x-1/2 z-50 max-w-md w-[calc(100%-32px)] px-gutter-lg py-gutter-sm rounded-md border shadow-lg flex items-center justify-between gap-gutter-sm ${toastToneClass}`}
        >
          <span className="text-label-md">{toast.message}</span>
          <button
            type="button"
            onClick={() => setToast(null)}
            aria-label="Dismiss message"
            className="shrink-0 opacity-80 hover:opacity-100 cursor-pointer"
          >
            <Icon name="close" className="text-body-lg" />
          </button>
        </div>
      )}
    </>
  );
}
