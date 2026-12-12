import { Icon } from '../components/Icon';
import { AppFooter } from '../components/Shell';
import { CATEGORY_META, STATUS_META } from '../data/campusData';
import { DemoUser, IncidentReport, ReportStatus } from '../types';

interface MyReportDetailScreenProps {
  user: DemoUser;
  report: IncidentReport;
  onBack: () => void;
  onUpdateStatus: (reportId: string, nextStatus: ReportStatus) => void;
}

const TIMELINE_ORDER: ReportStatus[] = ['alerting', 'acknowledged', 'in_progress', 'resolved'];

export function MyReportDetailScreen({
  user,
  report,
  onBack,
  onUpdateStatus,
}: MyReportDetailScreenProps) {
  const catMeta = CATEGORY_META[report.category];
  // Match S09 detail pill: reflect latest timeline status when present
  const latestTimelineStatus = report.timeline[0]?.status;
  const displayStatus: ReportStatus =
    latestTimelineStatus && latestTimelineStatus !== 'reported'
      ? latestTimelineStatus
      : report.status;
  const headerStatusMeta = STATUS_META[displayStatus];

  const canManageStatus =
    user.role === 'faculty' || user.role === 'responder' || user.role === 'admin';
  const currentIndex = TIMELINE_ORDER.indexOf(displayStatus);

  return (
    <div className="bg-light-background text-light-on-surface font-body min-h-screen flex flex-col justify-between">
      <div className="flex flex-col flex-1 w-full">
        <header className="sticky top-0 z-20 bg-light-surface-container-lowest border-b border-light-outline-variant w-full">
          <div className="max-w-2xl mx-auto px-gutter-md py-gutter-sm flex items-center justify-between gap-gutter-sm">
            <button
              type="button"
              onClick={onBack}
              aria-label="Back to My Reports"
              className="min-w-[44px] min-h-[44px] inline-flex items-center justify-center rounded text-light-on-surface hover:bg-light-surface-container transition-colors duration-state-change cursor-pointer"
            >
              <Icon name="arrow_back" className="text-title-lg" />
            </button>
            <span className="font-mono text-mono-md text-light-on-surface tabular-nums">
              {report.id}
            </span>
            <span
              className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full shrink-0 ${headerStatusMeta.pillClass}`}
            >
              <Icon name={headerStatusMeta.icon} className="text-body-sm" />
              <span className="text-label-sm">{headerStatusMeta.shortLabel}</span>
            </span>
          </div>
        </header>

        <main className="flex-1 w-full max-w-2xl mx-auto px-gutter-lg py-gutter-lg flex flex-col gap-gutter-lg">
          {/* Summary Card */}
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg shadow-sm flex flex-col gap-gutter-sm">
            <div className="flex items-center justify-between gap-gutter-sm">
              <span
                className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full ${catMeta.pillClass}`}
              >
                <Icon name={catMeta.icon} className="text-body-sm" />
                <span className="text-label-sm">
                  {catMeta.label} · {report.severity}
                </span>
              </span>
              <span className="text-body-sm text-light-on-surface-variant tabular-nums">
                {report.submittedAt}
              </span>
            </div>
            <h1 className="font-headline text-headline-md text-light-on-surface">{report.title}</h1>
            <p className="text-body-md text-light-on-surface-variant">
              Zone: {report.zoneLabel}
              {report.locationDetail ? ` (${report.locationDetail})` : ''}
            </p>
            {report.description && (
              <p className="text-body-md text-light-on-surface pt-gutter-xs border-t border-light-outline-variant">
                {report.description}
              </p>
            )}
            {report.photoDataUrl && (
              <div className="pt-gutter-sm">
                <img
                  src={report.photoDataUrl}
                  alt={report.photoName ?? 'Attached report photo'}
                  className="w-full max-h-60 object-cover rounded border border-light-outline-variant"
                />
              </div>
            )}
          </section>

          {/* Permitted Public Timeline (No internal notes or audit) */}
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
            <h2 className="text-title-md text-light-on-surface">Public Response Timeline</h2>

            <ol className="flex flex-col gap-gutter-md">
              {report.timeline.map((entry) => {
                const circleClass =
                  entry.status === 'reported'
                    ? 'bg-light-surface-container text-light-on-surface'
                    : STATUS_META[entry.status].circleClass;
                const iconName =
                  entry.status === 'reported' ? 'flag' : STATUS_META[entry.status].icon;

                return (
                  <li key={entry.id} className="flex items-start gap-gutter-md">
                    <span
                      className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${circleClass}`}
                    >
                      <Icon name={iconName} className="text-body-md" />
                    </span>
                    <div className="flex flex-col gap-gutter-xs">
                      <span className="text-label-lg text-light-on-surface">{entry.label}</span>
                      <span className="text-body-sm text-light-on-surface-variant">
                        {entry.description}
                      </span>
                      <span className="font-mono text-mono-md text-light-on-surface-variant tabular-nums">
                        {entry.time}
                      </span>
                    </div>
                  </li>
                );
              })}
            </ol>
          </section>

          {/* Role-Gated Responder / Admin Status Controls (hidden for Students) */}
          {canManageStatus && displayStatus !== 'resolved' && (
            <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-sm">
              <div className="flex items-center justify-between">
                <h2 className="text-title-md text-light-on-surface">Update Response Status</h2>
                <span className="text-label-sm px-gutter-sm py-gutter-xs rounded-full bg-light-surface-container text-light-on-surface-variant">
                  {user.roleLabel} Demo Action
                </span>
              </div>
              <div className="flex flex-wrap gap-gutter-sm pt-gutter-xs">
                {TIMELINE_ORDER.slice(currentIndex + 1).map((nextStatus) => {
                  const meta = STATUS_META[nextStatus];
                  return (
                    <button
                      key={nextStatus}
                      type="button"
                      onClick={() => onUpdateStatus(report.id, nextStatus)}
                      className="min-h-[40px] px-gutter-md rounded border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-primary hover:text-light-on-primary text-label-md transition-colors duration-state-change inline-flex items-center gap-gutter-xs cursor-pointer"
                    >
                      <Icon name={meta.icon} className="text-body-md" />
                      <span>Mark {meta.shortLabel}</span>
                    </button>
                  );
                })}
              </div>
            </section>
          )}
        </main>
      </div>

      <AppFooter variant="light-low" />
    </div>
  );
}
