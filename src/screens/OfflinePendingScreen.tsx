import { useState } from 'react';
import { Icon } from '../components/Icon';
import { StudentShell } from '../components/Shell';
import { AppRoute, DemoUser, OfflineQueuedReport } from '../types';

interface OfflinePendingScreenProps {
  user: DemoUser;
  isOnline: boolean;
  queue: OfflineQueuedReport[];
  unreadAlertCount: number;
  onToggleOnline: () => void;
  onRetryOne: (idempotencyKey: string) => Promise<void>;
  onRetryAll: () => Promise<boolean>;
  onNavigate: (route: AppRoute) => void;
  onSignOut: () => void;
  onResetDemo: () => void;
}

export function OfflinePendingScreen({
  user,
  isOnline,
  queue,
  unreadAlertCount,
  onToggleOnline,
  onRetryOne,
  onRetryAll,
  onNavigate,
  onSignOut,
  onResetDemo,
}: OfflinePendingScreenProps) {
  const [syncingAll, setSyncingAll] = useState(false);

  const handleSyncAll = async () => {
    setSyncingAll(true);
    await onRetryAll();
    setSyncingAll(false);
  };

  return (
    <StudentShell
      activeTab="reports"
      user={user}
      isOnline={isOnline}
      unreadAlertCount={unreadAlertCount}
      offlineQueueCount={queue.length}
      onToggleOnline={onToggleOnline}
      onNavigate={onNavigate}
      onSignOut={onSignOut}
      onResetDemo={onResetDemo}
    >
      <div className="flex flex-col gap-gutter-md">
        <div className="flex items-center justify-between gap-gutter-sm">
          <h1 className="font-headline text-headline-lg text-light-on-surface">
            Offline Pending Queue
          </h1>
          <span className="text-label-md text-light-on-surface-variant tabular-nums">
            {queue.length} Queued
          </span>
        </div>

        <div
          role="alert"
          className="p-gutter-md rounded-md bg-emergency-tint border border-emergency text-on-emergency-tint flex items-start gap-gutter-sm"
        >
          <Icon name="warning" className="text-title-md shrink-0" />
          <p className="text-body-sm">
            Saved locally only. These reports have <strong>not</strong> reached responders.
            Auto-retry runs when connectivity returns, using idempotency keys to prevent duplicates.
          </p>
        </div>

        {/* Helpful sync-all bar when online and items remain queued */}
        {isOnline && queue.length > 0 && (
          <div className="p-gutter-md rounded-md bg-resolved-tint border border-resolved text-on-resolved-tint flex flex-wrap items-center justify-between gap-gutter-sm">
            <div className="flex items-center gap-gutter-sm">
              <Icon name="wifi" className="text-title-md shrink-0" />
              <span className="text-body-sm">
                Connection is online. Ready to transmit queued reports to responders.
              </span>
            </div>
            <button
              type="button"
              disabled={syncingAll}
              onClick={handleSyncAll}
              className="min-h-[36px] px-gutter-md rounded bg-light-primary text-light-on-primary text-label-sm inline-flex items-center gap-gutter-xs hover:bg-light-secondary transition-colors duration-state-change disabled:opacity-60 cursor-pointer"
            >
              <Icon name="sync" className={`text-body-md ${syncingAll ? 'animate-spin' : ''}`} />
              <span>{syncingAll ? 'Syncing...' : 'Sync All Now'}</span>
            </button>
          </div>
        )}

        {queue.length === 0 ? (
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-xl shadow-sm text-center flex flex-col items-center gap-gutter-md">
            <div className="w-12 h-12 rounded-full bg-resolved-tint text-on-resolved-tint flex items-center justify-center">
              <Icon name="cloud_done" className="text-headline-md" />
            </div>
            <div className="flex flex-col gap-gutter-xs">
              <h2 className="text-title-md text-light-on-surface">All Queued Reports Synced</h2>
              <p className="text-body-sm text-light-on-surface-variant">
                Every locally saved report has been confirmed by the server and moved to My Reports.
              </p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate({ screen: 'reports' })}
              className="min-h-[44px] px-gutter-xl rounded bg-light-primary text-light-on-primary hover:bg-light-secondary transition-colors duration-state-change text-label-lg cursor-pointer"
            >
              View My Reports
            </button>
          </section>
        ) : (
          <section className="flex flex-col gap-gutter-md">
            {queue.map((item) => {
              const isFailed = item.status === 'sync_failed';
              const isSyncing = item.status === 'syncing';

              return (
                <article
                  key={item.idempotencyKey}
                  className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md shadow-sm flex flex-col gap-gutter-sm"
                >
                  <div className="flex items-center justify-between gap-gutter-sm">
                    <span className="font-mono text-mono-md text-light-on-surface-variant tabular-nums">
                      KEY: {item.idempotencyKey}
                    </span>
                    <span
                      className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full shrink-0 ${
                        isFailed
                          ? 'bg-emergency-tint text-on-emergency-tint'
                          : isSyncing
                            ? 'bg-announcement-tint text-on-announcement-tint'
                            : 'bg-warning-tint text-on-warning-tint'
                      }`}
                    >
                      <Icon
                        name={isFailed ? 'sync_problem' : isSyncing ? 'sync' : 'schedule'}
                        className={`text-body-sm ${isSyncing ? 'animate-spin' : ''}`}
                      />
                      <span className="text-label-sm">
                        {isFailed ? 'Sync Failed' : isSyncing ? 'Syncing' : 'Saved Locally'}
                      </span>
                    </span>
                  </div>
                  <h2 className="text-title-md text-light-on-surface">{item.title}</h2>
                  <span className="text-body-sm text-light-on-surface-variant tabular-nums">
                    Last attempt: {item.lastAttempt} · {item.statusNote}
                  </span>
                  <button
                    type="button"
                    disabled={isSyncing}
                    onClick={() => onRetryOne(item.idempotencyKey)}
                    className={`min-h-[44px] w-full rounded transition-colors duration-state-change flex items-center justify-center gap-gutter-xs disabled:opacity-60 cursor-pointer ${
                      isFailed
                        ? 'border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface hover:bg-light-surface-container'
                        : 'bg-light-primary text-light-on-primary hover:bg-light-secondary'
                    }`}
                  >
                    <Icon name="sync" className={`text-title-md ${isSyncing ? 'animate-spin' : ''}`} />
                    <span className="text-label-lg">
                      {isSyncing ? 'Retrying Sync...' : 'Retry Sync'}
                    </span>
                  </button>
                </article>
              );
            })}
          </section>
        )}
      </div>
    </StudentShell>
  );
}
