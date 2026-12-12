export type UserRole = 'student' | 'faculty' | 'responder' | 'admin';

export interface DemoUser {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  roleLabel: string;
  zone: string;
  icon: string;
}

export type EmergencyCategory = 'fire' | 'medical' | 'sos' | 'security' | 'confidential';

export type ReportStatus = 'alerting' | 'acknowledged' | 'in_progress' | 'resolved';

export type ZoneId = 'block-a' | 'block-b' | 'library' | 'hostel' | 'canteen' | 'playground';

export interface ZoneInfo {
  id: ZoneId;
  shortName: string;
  fullName: string;
  adjacentIds: ZoneId[];
  routingNote: string;
}

export interface TimelineEntry {
  id: string;
  status: ReportStatus | 'reported';
  label: string;
  description: string;
  time: string;
}

export interface IncidentReport {
  id: string;
  title: string;
  category: EmergencyCategory;
  severity: string;
  zoneId: ZoneId;
  zoneLabel: string;
  locationDetail?: string;
  description?: string;
  photoDataUrl?: string;
  photoName?: string;
  status: ReportStatus;
  submittedAt: string;
  createdAtMs: number;
  timeline: TimelineEntry[];
  idempotencyKey?: string;
}

export type AlertCategory = 'fire' | 'medical' | 'announcement' | 'resolved' | 'security' | 'sos';

export interface AlertItem {
  id: string;
  category: AlertCategory;
  badgeLabel: string;
  detailBadgeLabel: string;
  statusBadge: string;
  title: string;
  dashboardTitle?: string;
  summary: string;
  dashboardSummary?: string;
  fullBody: string;
  timeLabel: string;
  dashboardTimeLabel?: string;
  timestampMono: string;
  unread: boolean;
  affectedZones: string[];
  instructions: string[];
  zoneId?: ZoneId;
  showOnDashboard?: boolean;
}

export interface EmergencyContact {
  id: string;
  name: string;
  department: string;
  phoneDisplay: string;
  phoneHref: string;
  verified: boolean;
}

export type OfflineSyncStatus = 'saved_locally' | 'sync_failed' | 'syncing';

export interface OfflineQueuedReport {
  idempotencyKey: string;
  title: string;
  category: EmergencyCategory;
  zoneId: ZoneId;
  description?: string;
  photoDataUrl?: string;
  photoName?: string;
  status: OfflineSyncStatus;
  lastAttempt: string;
  statusNote: string;
}

export type AppRoute =
  | { screen: 'login' }
  | { screen: 'access-denied'; attemptedRoute?: string }
  | { screen: 'offline' }
  | { screen: 'dashboard' }
  | { screen: 'report' }
  | { screen: 'report-confirmation'; reportId: string }
  | { screen: 'reports' }
  | { screen: 'report-detail'; reportId: string }
  | { screen: 'alerts' }
  | { screen: 'alert-detail'; alertId: string }
  | { screen: 'contacts' }
  | { screen: 'offline-queue' };
