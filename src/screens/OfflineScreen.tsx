import { useState } from 'react';
import { Icon } from '../components/Icon';
import { AppFooter } from '../components/Shell';

interface OfflineScreenProps {
  pendingCount: number;
  isOnline: boolean;
  onRetrySync: () => Promise<boolean>;
  onReconnect: () => void;
  onViewQueue: () => void;
  onBackToDashboard: () => void;
}

export function OfflineScreen({
  pendingCount,
  isOnline,
  onRetrySync,
  onReconnect,
  onViewQueue,
  onBackToDashboard,
}: OfflineScreenProps) {
  const [syncing, setSyncing] = useState(false);
  const [attemptFailed, setAttemptFailed] = useState(false);

  const handleRetry = async () => {
    setSyncing(true);
    setAttemptFailed(false);
    const succeeded = await onRetrySync();
    setSyncing(false);
    if (!succeeded) {
      setAttemptFailed(true);
    }
  };

  const syncLabel = syncing
    ? 'Checking...'
    : pendingCount === 0
      ? 'All Synced'
      : attemptFailed
        ? 'Still Offline'
        : 'Waiting to Sync';

  return (
    <div className="bg-light-background text-light-on-surface font-body min-h-screen flex flex-col justify-between">
      <main className="flex-1 flex items-center justify-center p-gutter-xl">
        <section className="w-full max-w-xl bg-light-surface-container-lowest border border-light-outline-variant rounded-lg p-gutter-xl shadow-sm flex flex-col gap-gutter-lg">
          <div className="flex items-start justify-between gap-gutter-md">
            <div className="flex items-center gap-gutter-md">
              <div className="w-12 h-12 rounded-full bg-warning-tint text-on-warning-tint flex items-center justify-center shrink-0">
                <Icon name={isOnline ? 'wifi' : 'wifi_off'} className="text-headline-md" />
              </div>
              <div>
                <span className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full bg-warning-tint text-on-warning-tint mb-gutter-xs">
                  <Icon name={isOnline ? 'cloud_done' : 'cloud_off'} className="text-body-sm" />
                  <span className="text-label-sm">
                    {isOnline ? 'Connection Restored' : 'Offline · No Internet Connection'}
                  </span>
                </span>
                <h1 className="font-headline text-headline-lg text-light-on-surface">
                  You Are Currently Offline
                </h1>
              </div>
            </div>
          </div>

          <div
            role="alert"
            className="p-gutter-md rounded-md bg-emergency-tint border border-emergency text-on-emergency-tint flex items-start gap-gutter-sm"
          >
            <Icon name="info" className="text-title-lg shrink-0" />
            <p className="text-body-md">
              Reports saved locally have <strong>not</strong> reached campus responders yet.
              Delivery requires internet or cellular connectivity. If this is an immediate
              life-safety emergency, call official emergency services directly.
            </p>
          </div>

          <div className="grid grid-cols-2 gap-gutter-md">
            <div className="p-gutter-md rounded-md bg-light-surface-container-low border border-light-outline-variant">
              <span className="text-label-sm text-light-on-surface-variant block">
                Pending Local Queue
              </span>
              <span className="font-headline text-headline-lg text-light-on-surface tabular-nums">
                {pendingCount} {pendingCount === 1 ? 'Report' : 'Reports'}
              </span>
            </div>
            <div className="p-gutter-md rounded-md bg-light-surface-container-low border border-light-outline-variant">
              <span className="text-label-sm text-light-on-surface-variant block">Sync State</span>
              <span
                className={`text-title-md ${
                  attemptFailed
                    ? 'text-on-emergency-tint'
                    : pendingCount === 0
                      ? 'text-on-resolved-tint'
                      : 'text-on-warning-tint'
                }`}
              >
                {syncLabel}
              </span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-gutter-md pt-gutter-sm">
            <button
              type="button"
              disabled={syncing}
              onClick={handleRetry}
              className="min-h-[44px] px-gutter-xl py-gutter-sm rounded bg-light-primary text-light-on-primary hover:bg-light-secondary transition-colors duration-state-change inline-flex items-center justify-center gap-gutter-sm disabled:opacity-60 cursor-pointer"
            >
              <Icon name="sync" className={`text-title-md ${syncing ? 'animate-spin' : ''}`} />
              <span className="text-label-lg">{syncing ? 'Retrying...' : 'Retry Sync Now'}</span>
            </button>
            <button
              type="button"
              onClick={onViewQueue}
              className="min-h-[44px] px-gutter-lg py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface hover:bg-light-surface-container transition-colors duration-state-change inline-flex items-center justify-center cursor-pointer"
            >
              <span className="text-label-lg">View Offline Queue</span>
            </button>
            {!isOnline ? (
              <button
                type="button"
                onClick={onReconnect}
                className="min-h-[44px] px-gutter-md py-gutter-sm rounded text-label-md text-light-on-surface-variant hover:text-light-on-surface hover:bg-light-surface-container transition-colors duration-state-change inline-flex items-center justify-center gap-gutter-xs cursor-pointer"
              >
                <Icon name="wifi" className="text-body-lg" />
                Go Online
              </button>
            ) : (
              <button
                type="button"
                onClick={onBackToDashboard}
                className="min-h-[44px] px-gutter-md py-gutter-sm rounded text-label-md text-light-on-surface-variant hover:text-light-on-surface hover:bg-light-surface-container transition-colors duration-state-change inline-flex items-center justify-center cursor-pointer"
              >
                Back to Dashboard
              </button>
            )}
          </div>
        </section>
      </main>

      <AppFooter variant="light" />
    </div>
  );
}
