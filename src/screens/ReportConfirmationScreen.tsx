import { Icon } from '../components/Icon';
import { AppFooter } from '../components/Shell';
import { CATEGORY_META, getZoneById, STATUS_META } from '../data/campusData';
import { IncidentReport } from '../types';

interface ReportConfirmationScreenProps {
  report: IncidentReport;
  onViewTimeline: (reportId: string) => void;
  onBackToDashboard: () => void;
}

export function ReportConfirmationScreen({
  report,
  onViewTimeline,
  onBackToDashboard,
}: ReportConfirmationScreenProps) {
  const catMeta = CATEGORY_META[report.category];
  const statusMeta = STATUS_META[report.status];
  const zone = getZoneById(report.zoneId);
  const adjacentNames = zone.adjacentIds.map((id) => getZoneById(id).shortName).join(', ');

  return (
    <div className="bg-light-background text-light-on-surface font-body min-h-screen flex flex-col justify-between">
      <div className="flex flex-col flex-1 w-full">
        <header className="bg-light-surface-container-lowest border-b border-light-outline-variant w-full">
          <div className="max-w-2xl mx-auto px-gutter-lg py-gutter-md flex items-center justify-between gap-gutter-sm">
            <h1 className="font-headline text-title-md text-light-on-surface">
              Report Confirmation
            </h1>
            <span className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full bg-resolved-tint text-on-resolved-tint shrink-0">
              <Icon name="cloud_done" className="text-body-sm" />
              <span className="text-label-sm">Server Confirmed</span>
            </span>
          </div>
        </header>

        <main className="flex-1 w-full max-w-2xl mx-auto px-gutter-lg py-gutter-xl flex flex-col gap-gutter-lg">
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-lg p-gutter-xl shadow-sm flex flex-col items-center text-center gap-gutter-md">
            <div className="w-14 h-14 rounded-full bg-resolved-tint text-on-resolved-tint flex items-center justify-center">
              <Icon name="check_circle" className="text-headline-lg" />
            </div>
            <div className="flex flex-col gap-gutter-xs">
              <span className="text-label-sm text-light-on-surface-variant uppercase tracking-wide">
                Incident Reference
              </span>
              <span className="font-mono text-headline-lg text-light-on-surface tabular-nums">
                {report.id}
              </span>
            </div>
            <p className="text-body-md text-light-on-surface-variant text-pretty">
              {report.category === 'confidential' ? (
                <>
                  Your confidential report for <strong>{zone.shortName}</strong> is confirmed and
                  routed strictly to Campus Admin and designated safety officers. Human
                  acknowledgement is pending.
                </>
              ) : (
                <>
                  Your report is confirmed and routed to responders in{' '}
                  <strong>{zone.shortName}</strong> and adjacent zones ({adjacentNames}). Human
                  acknowledgement is pending.
                </>
              )}
            </p>
          </section>

          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
            <div className="flex items-center justify-between py-gutter-xs border-b border-light-outline-variant gap-gutter-sm">
              <span className="text-body-sm text-light-on-surface-variant">Category</span>
              <span
                className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full ${catMeta.pillClass}`}
              >
                <Icon name={catMeta.icon} className="text-body-sm" />
                <span className="text-label-sm">
                  {catMeta.label} · {report.severity}
                </span>
              </span>
            </div>
            <div className="flex items-center justify-between py-gutter-xs border-b border-light-outline-variant gap-gutter-sm">
              <span className="text-body-sm text-light-on-surface-variant">Zone</span>
              <span className="text-label-md text-light-on-surface text-right">
                {report.zoneLabel}
              </span>
            </div>
            <div className="flex items-center justify-between py-gutter-xs border-b border-light-outline-variant gap-gutter-sm">
              <span className="text-body-sm text-light-on-surface-variant">Submitted Time</span>
              <span className="font-mono text-mono-md text-light-on-surface tabular-nums">
                {report.submittedAt}
              </span>
            </div>
            {report.photoName && (
              <div className="flex items-center justify-between py-gutter-xs border-b border-light-outline-variant gap-gutter-sm">
                <span className="text-body-sm text-light-on-surface-variant">Attachment</span>
                <span className="text-label-md text-light-on-surface truncate max-w-[220px]">
                  {report.photoName}
                </span>
              </div>
            )}
            <div className="flex items-center justify-between py-gutter-xs gap-gutter-sm">
              <span className="text-body-sm text-light-on-surface-variant">Current Status</span>
              <span
                className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full ${statusMeta.pillClass}`}
              >
                <Icon name={statusMeta.icon} className="text-body-sm" />
                <span className="text-label-sm">{statusMeta.label}</span>
              </span>
            </div>
          </section>

          <div className="flex flex-col gap-gutter-sm">
            <button
              type="button"
              onClick={() => onViewTimeline(report.id)}
              className="min-h-[44px] w-full rounded bg-light-primary text-light-on-primary hover:bg-light-secondary transition-colors duration-state-change flex items-center justify-center gap-gutter-sm cursor-pointer"
            >
              <span className="text-label-lg">View My Report Timeline</span>
            </button>
            <button
              type="button"
              onClick={onBackToDashboard}
              className="min-h-[44px] w-full rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface hover:bg-light-surface-container transition-colors duration-state-change flex items-center justify-center cursor-pointer"
            >
              <span className="text-label-lg">Back to Student Dashboard</span>
            </button>
          </div>
        </main>
      </div>

      <AppFooter variant="light-low" />
    </div>
  );
}
