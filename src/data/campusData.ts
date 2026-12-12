import {
  AlertCategory,
  AlertItem,
  DemoUser,
  EmergencyCategory,
  EmergencyContact,
  IncidentReport,
  OfflineQueuedReport,
  ReportStatus,
  ZoneId,
  ZoneInfo,
} from '../types';

export const DEMO_USERS: DemoUser[] = [
  {
    id: 'usr-student-1',
    name: 'Aarav Sharma',
    email: 'student@suraksha.demo',
    role: 'student',
    roleLabel: 'Student',
    zone: 'Block B',
    icon: 'school',
  },
  {
    id: 'usr-faculty-1',
    name: 'Dr. Priya Nair',
    email: 'faculty@suraksha.demo',
    role: 'faculty',
    roleLabel: 'Faculty',
    zone: 'Block A',
    icon: 'supervisor_account',
  },
  {
    id: 'usr-responder-1',
    name: 'Insp. Vikram Rao',
    email: 'responder@suraksha.demo',
    role: 'responder',
    roleLabel: 'Responder',
    zone: 'All Zones',
    icon: 'local_police',
  },
  {
    id: 'usr-admin-1',
    name: 'Meera Kulkarni',
    email: 'admin@suraksha.demo',
    role: 'admin',
    roleLabel: 'Admin',
    zone: 'Safety Office',
    icon: 'admin_panel_settings',
  },
];

export const CAMPUS_ZONES: ZoneInfo[] = [
  {
    id: 'block-b',
    shortName: 'Block B',
    fullName: 'Block B — Science & Labs',
    adjacentIds: ['block-a', 'library'],
    routingNote: 'Routes to Block B and adjacent Block A & Library responders.',
  },
  {
    id: 'block-a',
    shortName: 'Block A',
    fullName: 'Block A — Main Academic',
    adjacentIds: ['block-b', 'library'],
    routingNote: 'Routes to Block A and adjacent Block B & Library responders.',
  },
  {
    id: 'library',
    shortName: 'Library',
    fullName: 'Library — Central Reading Hall',
    adjacentIds: ['block-a', 'block-b', 'canteen'],
    routingNote: 'Routes to Library and adjacent Block A, Block B & Canteen responders.',
  },
  {
    id: 'hostel',
    shortName: 'Hostel',
    fullName: 'Hostel — Residential Wings',
    adjacentIds: ['canteen', 'playground'],
    routingNote: 'Routes to Hostel and adjacent Canteen & Playground responders.',
  },
  {
    id: 'canteen',
    shortName: 'Canteen',
    fullName: 'Canteen — Dining Plaza',
    adjacentIds: ['library', 'hostel', 'playground'],
    routingNote: 'Routes to Canteen and adjacent Library, Hostel & Playground responders.',
  },
  {
    id: 'playground',
    shortName: 'Playground',
    fullName: 'Playground — Sports Complex',
    adjacentIds: ['hostel', 'canteen'],
    routingNote: 'Routes to Playground and adjacent Hostel & Canteen responders.',
  },
];

export const ZONE_DISPLAY_ORDER: ZoneId[] = [
  'block-a',
  'block-b',
  'library',
  'hostel',
  'canteen',
  'playground',
];

export function getZoneById(id: ZoneId): ZoneInfo {
  return CAMPUS_ZONES.find((z) => z.id === id) ?? CAMPUS_ZONES[0];
}

export const CATEGORY_META: Record<
  EmergencyCategory,
  {
    label: string;
    fullLabel: string;
    severity: string;
    icon: string;
    pillClass: string;
    selectedCardClass: string;
    iconColorClass: string;
    defaultTitle: string;
  }
> = {
  fire: {
    label: 'Fire',
    fullLabel: 'Fire',
    severity: 'Critical',
    icon: 'local_fire_department',
    pillClass: 'bg-fire-tint text-on-fire-tint',
    selectedCardClass: 'border-2 border-fire bg-fire-tint text-on-fire-tint',
    iconColorClass: 'text-fire',
    defaultTitle: 'Fire / Smoke Hazard Reported',
  },
  medical: {
    label: 'Medical',
    fullLabel: 'Medical',
    severity: 'Urgent',
    icon: 'cardiology',
    pillClass: 'bg-medical-tint text-on-medical-tint',
    selectedCardClass: 'border-2 border-medical bg-medical-tint text-on-medical-tint',
    iconColorClass: 'text-medical',
    defaultTitle: 'Medical Assistance Requested',
  },
  sos: {
    label: 'SOS',
    fullLabel: 'SOS',
    severity: 'Critical',
    icon: 'e911_emergency',
    pillClass: 'bg-emergency-tint text-on-emergency-tint',
    selectedCardClass: 'border-2 border-emergency bg-emergency-tint text-on-emergency-tint',
    iconColorClass: 'text-emergency',
    defaultTitle: 'Immediate SOS Distress Call',
  },
  security: {
    label: 'Security',
    fullLabel: 'Security',
    severity: 'High',
    icon: 'shield',
    pillClass: 'bg-security-tint text-on-security-tint',
    selectedCardClass: 'border-2 border-security bg-security-tint text-on-security-tint',
    iconColorClass: 'text-security',
    defaultTitle: 'Security Concern Reported',
  },
  confidential: {
    label: 'Confidential',
    fullLabel: 'Confidential Report',
    severity: 'Restricted',
    icon: 'lock',
    pillClass: 'bg-confidential-tint text-on-confidential-tint',
    selectedCardClass: 'border-2 border-confidential bg-confidential-tint text-on-confidential-tint',
    iconColorClass: 'text-confidential',
    defaultTitle: 'Confidential Safety Report',
  },
};

export const STATUS_META: Record<
  ReportStatus,
  {
    label: string;
    shortLabel: string;
    icon: string;
    pillClass: string;
    circleClass: string;
  }
> = {
  alerting: {
    label: 'Alerting',
    shortLabel: 'Alerting',
    icon: 'notifications_active',
    pillClass: 'bg-warning-tint text-on-warning-tint',
    circleClass: 'bg-warning-tint text-on-warning-tint',
  },
  acknowledged: {
    label: 'Acknowledged',
    shortLabel: 'Acknowledged',
    icon: 'thumb_up',
    pillClass: 'bg-resolved-tint text-on-resolved-tint',
    circleClass: 'bg-resolved-tint text-on-resolved-tint',
  },
  in_progress: {
    label: 'Response In Progress',
    shortLabel: 'In Progress',
    icon: 'directions_run',
    pillClass: 'bg-announcement-tint text-on-announcement-tint',
    circleClass: 'bg-announcement-tint text-on-announcement-tint',
  },
  resolved: {
    label: 'Resolved',
    shortLabel: 'Resolved',
    icon: 'check_circle',
    pillClass: 'bg-resolved-tint text-on-resolved-tint',
    circleClass: 'bg-resolved-tint text-on-resolved-tint',
  },
};

export const ALERT_STYLE_META: Record<
  AlertCategory,
  {
    icon: string;
    pillClass: string;
    unreadTextClass: string;
    borderUnreadClass: string;
  }
> = {
  fire: {
    icon: 'local_fire_department',
    pillClass: 'bg-fire-tint text-on-fire-tint',
    unreadTextClass: 'text-emergency',
    borderUnreadClass: 'border-2 border-fire',
  },
  medical: {
    icon: 'cardiology',
    pillClass: 'bg-medical-tint text-on-medical-tint',
    unreadTextClass: 'text-medical',
    borderUnreadClass: 'border-2 border-medical',
  },
  sos: {
    icon: 'e911_emergency',
    pillClass: 'bg-emergency-tint text-on-emergency-tint',
    unreadTextClass: 'text-emergency',
    borderUnreadClass: 'border-2 border-emergency',
  },
  security: {
    icon: 'shield',
    pillClass: 'bg-security-tint text-on-security-tint',
    unreadTextClass: 'text-security',
    borderUnreadClass: 'border border-light-outline-variant',
  },
  announcement: {
    icon: 'campaign',
    pillClass: 'bg-announcement-tint text-on-announcement-tint',
    unreadTextClass: 'text-announcement',
    borderUnreadClass: 'border border-light-outline-variant',
  },
  resolved: {
    icon: 'check_circle',
    pillClass: 'bg-resolved-tint text-on-resolved-tint',
    unreadTextClass: 'text-on-resolved-tint',
    borderUnreadClass: 'border border-light-outline-variant',
  },
};

export const INITIAL_REPORTS: IncidentReport[] = [
  {
    id: 'INC-2026-0419',
    title: 'Electrical Smoke — Chemistry Wing',
    category: 'fire',
    severity: 'Critical',
    zoneId: 'block-b',
    zoneLabel: 'Block B — Science & Labs',
    locationDetail: 'Floor 2, Lab 204',
    status: 'alerting',
    submittedAt: '11 Dec, 02:04',
    createdAtMs: 1796983440000,
    timeline: [
      {
        id: 'tl-419-4',
        status: 'in_progress',
        label: 'Response In Progress',
        description: 'Security Responder accepted assignment and is en route to Block B.',
        time: '02:06',
      },
      {
        id: 'tl-419-3',
        status: 'acknowledged',
        label: 'Acknowledged',
        description: 'First responder acknowledgement recorded.',
        time: '02:05',
      },
      {
        id: 'tl-419-2',
        status: 'alerting',
        label: 'Alerting',
        description: 'Routed to Block B and adjacent zones (Block A, Library).',
        time: '02:04',
      },
      {
        id: 'tl-419-1',
        status: 'reported',
        label: 'Reported',
        description: 'Report received and assigned reference INC-2026-0419.',
        time: '02:04',
      },
    ],
  },
  {
    id: 'INC-2026-0408',
    title: 'Sprained Ankle near Hostel Gate',
    category: 'medical',
    severity: 'Urgent',
    zoneId: 'hostel',
    zoneLabel: 'Hostel — Residential Wings',
    locationDetail: 'South Pedestrian Gate',
    status: 'in_progress',
    submittedAt: '10 Dec, 18:22',
    createdAtMs: 1796955720000,
    timeline: [
      {
        id: 'tl-408-3',
        status: 'in_progress',
        label: 'Response In Progress',
        description: 'Campus Medical Clinic nurse dispatched with first-aid kit and wheelchair.',
        time: '18:25',
      },
      {
        id: 'tl-408-2',
        status: 'acknowledged',
        label: 'Acknowledged',
        description: 'Medical clinic duty desk acknowledged the request.',
        time: '18:23',
      },
      {
        id: 'tl-408-1',
        status: 'reported',
        label: 'Reported',
        description: 'Report received and assigned reference INC-2026-0408.',
        time: '18:22',
      },
    ],
  },
  {
    id: 'INC-2026-0391',
    title: 'Unattended Bag at Library Entrance',
    category: 'security',
    severity: 'High',
    zoneId: 'library',
    zoneLabel: 'Library — Central Reading Hall',
    locationDetail: 'Main Turnstile Lobby',
    status: 'resolved',
    submittedAt: '08 Dec, 14:10',
    createdAtMs: 1796767800000,
    timeline: [
      {
        id: 'tl-391-4',
        status: 'resolved',
        label: 'Resolved',
        description: 'Owner verified at security desk; area cleared and normal entry resumed.',
        time: '14:32',
      },
      {
        id: 'tl-391-3',
        status: 'in_progress',
        label: 'Response In Progress',
        description: 'Security patrol inspecting lobby perimeter and verifying ID.',
        time: '14:14',
      },
      {
        id: 'tl-391-2',
        status: 'acknowledged',
        label: 'Acknowledged',
        description: 'Library security responder accepted incident.',
        time: '14:11',
      },
      {
        id: 'tl-391-1',
        status: 'reported',
        label: 'Reported',
        description: 'Report received and assigned reference INC-2026-0391.',
        time: '14:10',
      },
    ],
  },
];

export const INITIAL_ALERTS: AlertItem[] = [
  {
    id: 'alt-fire-block-b',
    category: 'fire',
    badgeLabel: 'Fire · Block B',
    detailBadgeLabel: 'Fire Advisory',
    statusBadge: 'Active',
    title: 'Evacuate Block B Lab 2 Corridor',
    dashboardTitle: 'Electrical Smoke — Chemistry Wing',
    summary: 'Electrical smoke reported. Use Stairwell East toward Block A lawn.',
    dashboardSummary: 'Status: Response In Progress · Avoid Lab 2 corridor.',
    fullBody:
      'Electrical smoke has been reported in Block B, Floor 2. Security responders and the Campus Fire Safety Officer are on site.',
    timeLabel: '02:04',
    dashboardTimeLabel: '01:48',
    timestampMono: '11 Dec, 02:04',
    unread: true,
    zoneId: 'block-b',
    affectedZones: ['Block B', 'Block A (Adjacent)', 'Library (Adjacent)'],
    instructions: [
      'Exit Block B Floor 2 calmly via Stairwell East.',
      'Do not use elevators while fire alarm is active.',
      'Assemble at the Block A North Lawn until All Clear is issued.',
    ],
    showOnDashboard: true,
  },
  {
    id: 'alt-ann-fire-drill',
    category: 'announcement',
    badgeLabel: 'Announcement',
    detailBadgeLabel: 'Campus Announcement',
    statusBadge: 'Advisory',
    title: 'Block A Scheduled Fire Drill at 16:00',
    dashboardTitle: 'Block A Scheduled Fire Drill at 16:00',
    summary: 'Campus-wide advisory from Campus Safety Office.',
    dashboardSummary: 'Campus-wide advisory · No action required unless in Block A.',
    fullBody:
      'A routine evacuation and alarm verification drill will be conducted in Block A (Main Academic) at 16:00 today. Expected duration is 20 minutes.',
    timeLabel: 'Yesterday',
    dashboardTimeLabel: 'Yesterday',
    timestampMono: '10 Dec, 11:30',
    unread: true,
    zoneId: 'block-a',
    affectedZones: ['Block A', 'All Zones (Advisory)'],
    instructions: [
      'Occupants in Block A should follow floor marshal directions during the bell.',
      'Classes in Block B, Library, and other zones will continue uninterrupted.',
      'If a real emergency occurs during the drill, submit a report immediately.',
    ],
    showOnDashboard: true,
  },
  {
    id: 'alt-clear-library',
    category: 'resolved',
    badgeLabel: 'All Clear · Library',
    detailBadgeLabel: 'All Clear Notice',
    statusBadge: 'Resolved',
    title: 'Library Entrance Cleared',
    summary: 'Security inspection completed; normal access resumed.',
    fullBody:
      'Campus Security has completed inspection of the unattended bag reported near the Central Reading Hall turnstiles. No hazard was found and normal access has resumed.',
    timeLabel: '08 Dec',
    timestampMono: '08 Dec, 14:32',
    unread: false,
    zoneId: 'library',
    affectedZones: ['Library'],
    instructions: [
      'Main reading hall turnstiles are now fully open.',
      'Keep personal belongings attended in shared campus spaces.',
    ],
    showOnDashboard: false,
  },
];

export const VERIFIED_CONTACTS: EmergencyContact[] = [
  {
    id: 'cnt-1',
    name: 'Campus Security Control',
    department: 'Security Department · 24/7 Desk',
    phoneDisplay: '+91 11 2659 0100',
    phoneHref: 'tel:+911126590100',
    verified: true,
  },
  {
    id: 'cnt-2',
    name: 'Campus Medical Clinic',
    department: 'Health & First Aid · Block A Ground',
    phoneDisplay: '+91 11 2659 0102',
    phoneHref: 'tel:+911126590102',
    verified: true,
  },
  {
    id: 'cnt-3',
    name: 'Fire Safety Officer',
    department: 'Fire & Hazard Unit · All Zones',
    phoneDisplay: '+91 11 2659 0101',
    phoneHref: 'tel:+911126590101',
    verified: true,
  },
  {
    id: 'cnt-4',
    name: 'Hostel Night Duty Warden',
    department: 'Student Affairs · Hostel Wing',
    phoneDisplay: '+91 11 2659 0108',
    phoneHref: 'tel:+911126590108',
    verified: true,
  },
  {
    id: 'cnt-5',
    name: 'Campus Ambulance Dispatch',
    department: 'Emergency Transport · Main Gate',
    phoneDisplay: '+91 11 2659 0103',
    phoneHref: 'tel:+911126590103',
    verified: true,
  },
  {
    id: 'cnt-6',
    name: 'Student Counseling Helpline',
    department: 'Confidential Support · 24/7 Line',
    phoneDisplay: '+91 11 2659 0112',
    phoneHref: 'tel:+911126590112',
    verified: true,
  },
  {
    id: 'cnt-7',
    name: 'Women Safety & Grievance Cell',
    department: 'Student Affairs · Block A Room 108',
    phoneDisplay: '+91 11 2659 0115',
    phoneHref: 'tel:+911126590115',
    verified: true,
  },
  {
    id: 'cnt-8',
    name: 'Electrical & Facilities Desk',
    department: 'Campus Maintenance · Utility Block',
    phoneDisplay: '+91 11 2659 0120',
    phoneHref: 'tel:+911126590120',
    verified: true,
  },
];

export const INITIAL_OFFLINE_QUEUE: OfflineQueuedReport[] = [
  {
    idempotencyKey: 'idem-901a-7f2c',
    title: 'Medical Assistance — Playground Track',
    category: 'medical',
    zoneId: 'playground',
    description: 'Runner dizzy near west track bleachers, needs cold pack and checkup.',
    status: 'saved_locally',
    lastAttempt: '11 Dec, 01:58',
    statusNote: 'Waiting to sync',
  },
  {
    idempotencyKey: 'idem-902b-3e19',
    title: 'Broken Gate Lock — Canteen Rear',
    category: 'security',
    zoneId: 'canteen',
    description: 'Service gate latch behind canteen kitchen is unable to lock securely.',
    status: 'sync_failed',
    lastAttempt: '11 Dec, 01:45',
    statusNote: 'Network timeout',
  },
];

export function formatShortDateTime(date: Date = new Date()): {
  full: string;
  time: string;
} {
  const day = String(date.getDate()).padStart(2, '0');
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const month = months[date.getMonth()];
  const hours = String(date.getHours()).padStart(2, '0');
  const mins = String(date.getMinutes()).padStart(2, '0');
  return {
    full: `${day} ${month}, ${hours}:${mins}`,
    time: `${hours}:${mins}`,
  };
}

export function generateIdempotencyKey(): string {
  const part1 = Math.floor(100 + Math.random() * 900);
  const letters = 'abcdef';
  const ch = letters[Math.floor(Math.random() * letters.length)];
  const part2 = Math.floor(0x1000 + Math.random() * 0xefff).toString(16);
  return `idem-${part1}${ch}-${part2}`;
}
