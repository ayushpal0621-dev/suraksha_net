import { Icon } from '../components/Icon';
import { AppFooter } from '../components/Shell';

interface AccessDeniedScreenProps {
  roleLabel: string;
  onBackToDashboard: () => void;
  onSwitchAccount: () => void;
}

export function AccessDeniedScreen({
  roleLabel,
  onBackToDashboard,
  onSwitchAccount,
}: AccessDeniedScreenProps) {
  return (
    <div className="bg-light-background text-light-on-surface font-body min-h-screen flex flex-col justify-between">
      <main className="flex-1 flex items-center justify-center p-gutter-xl">
        <section className="w-full max-w-lg bg-light-surface-container-lowest border border-light-outline-variant rounded-lg p-gutter-xl shadow-sm flex flex-col items-center text-center gap-gutter-lg">
          <div className="w-16 h-16 rounded-full bg-security-tint text-on-security-tint flex items-center justify-center">
            <Icon name="gpp_maybe" className="text-display-lg" />
          </div>
          <div className="flex flex-col gap-gutter-sm">
            <span className="inline-flex items-center justify-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full bg-security-tint text-on-security-tint self-center">
              <Icon name="lock" className="text-body-sm" />
              <span className="text-label-sm">403 · Role Restricted</span>
            </span>
            <h1 className="font-headline text-headline-lg text-light-on-surface">Access Denied</h1>
            <p className="text-body-md text-light-on-surface-variant text-pretty">
              Your current role ({roleLabel}) does not have permission to view this administrative
              or responder route. Frontend navigation is not a security boundary; server-side
              authorization enforces access.
            </p>
          </div>
          <div className="flex flex-wrap items-center justify-center gap-gutter-md w-full pt-gutter-sm">
            <button
              type="button"
              onClick={onBackToDashboard}
              className="min-h-[44px] px-gutter-xl py-gutter-sm rounded bg-light-primary text-light-on-primary hover:bg-light-secondary transition-colors duration-state-change inline-flex items-center justify-center gap-gutter-sm cursor-pointer"
            >
              <Icon name="home" className="text-title-md" />
              <span className="text-label-lg">Back to My Dashboard</span>
            </button>
            <button
              type="button"
              onClick={onSwitchAccount}
              className="min-h-[44px] px-gutter-lg py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface hover:bg-light-surface-container transition-colors duration-state-change inline-flex items-center justify-center cursor-pointer"
            >
              <span className="text-label-lg">Switch Demo Account</span>
            </button>
          </div>
        </section>
      </main>

      <AppFooter variant="light" />
    </div>
  );
}
