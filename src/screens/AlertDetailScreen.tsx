import { Icon } from '../components/Icon';
import { AppFooter } from '../components/Shell';
import { ALERT_STYLE_META } from '../data/campusData';
import { AlertItem } from '../types';

interface AlertDetailScreenProps {
  alert: AlertItem;
  onBack: () => void;
}

export function AlertDetailScreen({ alert, onBack }: AlertDetailScreenProps) {
  const style = ALERT_STYLE_META[alert.category];

  return (
    <div className="bg-light-background text-light-on-surface font-body min-h-screen flex flex-col justify-between">
      <div className="flex flex-col flex-1 w-full">
        <header className="sticky top-0 z-20 bg-light-surface-container-lowest border-b border-light-outline-variant w-full">
          <div className="max-w-2xl mx-auto px-gutter-md py-gutter-sm flex items-center justify-between gap-gutter-sm">
            <button
              type="button"
              onClick={onBack}
              aria-label="Back to Alerts"
              className="min-w-[44px] min-h-[44px] inline-flex items-center justify-center rounded text-light-on-surface hover:bg-light-surface-container transition-colors duration-state-change cursor-pointer"
            >
              <Icon name="arrow_back" className="text-title-lg" />
            </button>
            <h1 className="font-headline text-title-md text-light-on-surface">Alert Advisory</h1>
            <span
              className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full shrink-0 ${style.pillClass}`}
            >
              <Icon name={style.icon} className="text-body-sm" />
              <span className="text-label-sm">{alert.statusBadge}</span>
            </span>
          </div>
        </header>

        <main className="flex-1 w-full max-w-2xl mx-auto px-gutter-lg py-gutter-lg flex flex-col gap-gutter-lg">
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg shadow-sm flex flex-col gap-gutter-md">
            <div className="flex items-center justify-between gap-gutter-sm">
              <span
                className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full ${style.pillClass}`}
              >
                <Icon name={style.icon} className="text-body-sm" />
                <span className="text-label-sm">{alert.detailBadgeLabel}</span>
              </span>
              <span className="font-mono text-mono-md text-light-on-surface-variant tabular-nums">
                {alert.timestampMono}
              </span>
            </div>
            <h2 className="font-headline text-headline-md text-light-on-surface">{alert.title}</h2>
            <p className="text-body-md text-light-on-surface">{alert.fullBody}</p>
            <div className="flex flex-wrap items-center gap-gutter-xs pt-gutter-xs border-t border-light-outline-variant">
              <span className="text-label-sm text-light-on-surface-variant">Affected Zones:</span>
              {alert.affectedZones.map((zoneName) => (
                <span
                  key={zoneName}
                  className="px-gutter-sm py-gutter-xs rounded bg-light-surface-container text-light-on-surface text-label-sm"
                >
                  {zoneName}
                </span>
              ))}
            </div>
          </section>

          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col gap-gutter-md">
            <h3 className="text-title-md text-light-on-surface">Approved Safety Instructions</h3>
            <ul className="flex flex-col gap-gutter-sm list-disc pl-gutter-lg text-light-on-surface">
              {alert.instructions.map((step, idx) => (
                <li key={idx} className="text-body-md">
                  {step}
                </li>
              ))}
            </ul>
          </section>
        </main>
      </div>

      <AppFooter variant="light-low" />
    </div>
  );
}
