import { useState } from 'react';
import { Icon } from '../components/Icon';
import { StudentShell } from '../components/Shell';
import { VERIFIED_CONTACTS } from '../data/campusData';
import { AppRoute, DemoUser, EmergencyContact } from '../types';

interface EmergencyContactsScreenProps {
  user: DemoUser;
  isOnline: boolean;
  unreadAlertCount: number;
  offlineQueueCount: number;
  onToggleOnline: () => void;
  onNavigate: (route: AppRoute) => void;
  onSignOut: () => void;
  onResetDemo: () => void;
}

export function EmergencyContactsScreen({
  user,
  isOnline,
  unreadAlertCount,
  offlineQueueCount,
  onToggleOnline,
  onNavigate,
  onSignOut,
  onResetDemo,
}: EmergencyContactsScreenProps) {
  const [selectedContact, setSelectedContact] = useState<EmergencyContact | null>(null);
  const [copied, setCopied] = useState(false);

  const handleCopy = async (phone: string) => {
    try {
      await navigator.clipboard.writeText(phone);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  return (
    <StudentShell
      activeTab="contacts"
      user={user}
      isOnline={isOnline}
      unreadAlertCount={unreadAlertCount}
      offlineQueueCount={offlineQueueCount}
      onToggleOnline={onToggleOnline}
      onNavigate={onNavigate}
      onSignOut={onSignOut}
      onResetDemo={onResetDemo}
    >
      <div className="flex flex-col gap-gutter-md">
        <div className="flex items-center justify-between gap-gutter-sm">
          <h1 className="font-headline text-headline-lg text-light-on-surface">
            Verified Contacts
          </h1>
          <span className="text-label-md text-light-on-surface-variant tabular-nums">
            {VERIFIED_CONTACTS.length} Contacts
          </span>
        </div>

        <section className="flex flex-col gap-gutter-sm">
          {VERIFIED_CONTACTS.map((contact) => (
            <article
              key={contact.id}
              className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md flex items-center justify-between gap-gutter-sm"
            >
              <div className="flex flex-col gap-gutter-xs min-w-0">
                <div className="flex flex-wrap items-center gap-gutter-xs">
                  <h2 className="text-title-md text-light-on-surface">{contact.name}</h2>
                  {contact.verified && (
                    <span className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full bg-resolved-tint text-on-resolved-tint shrink-0">
                      <Icon name="verified" className="text-body-sm" />
                      <span className="text-label-sm">Verified</span>
                    </span>
                  )}
                </div>
                <span className="text-body-sm text-light-on-surface-variant">
                  {contact.department}
                </span>
              </div>
              <a
                href={contact.phoneHref}
                onClick={() => {
                  setCopied(false);
                  setSelectedContact(contact);
                }}
                className="min-w-[44px] min-h-[44px] px-gutter-md rounded bg-light-primary text-light-on-primary hover:bg-light-secondary transition-colors duration-state-change inline-flex items-center justify-center gap-gutter-xs shrink-0"
              >
                <Icon name="call" className="text-title-md" />
                <span className="text-label-md">Call</span>
              </a>
            </article>
          ))}
        </section>
      </div>

      {/* Inline Call Sheet for desktop / preview environments */}
      {selectedContact && (
        <div
          className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-gutter-lg"
          role="dialog"
          aria-modal="true"
          aria-label={`Contact ${selectedContact.name}`}
        >
          <button
            type="button"
            aria-label="Close call dialog"
            onClick={() => setSelectedContact(null)}
            className="fixed inset-0 bg-dark-background/50 cursor-pointer"
          />
          <div className="relative z-10 w-full max-w-sm bg-light-surface-container-lowest border border-light-outline-variant rounded-lg p-gutter-xl shadow-lg flex flex-col gap-gutter-md text-center">
            <div className="w-12 h-12 rounded-full bg-resolved-tint text-on-resolved-tint flex items-center justify-center mx-auto">
              <Icon name="call" className="text-headline-md" />
            </div>
            <div className="flex flex-col gap-gutter-xs">
              <span className="text-label-sm text-on-resolved-tint uppercase tracking-wide">
                Verified Campus Desk
              </span>
              <h2 className="font-headline text-title-lg text-light-on-surface">
                {selectedContact.name}
              </h2>
              <p className="text-body-sm text-light-on-surface-variant">
                {selectedContact.department}
              </p>
              <p className="font-mono text-title-lg text-light-on-surface tabular-nums pt-gutter-xs">
                {selectedContact.phoneDisplay}
              </p>
            </div>
            <div className="flex flex-col gap-gutter-sm pt-gutter-xs">
              <a
                href={selectedContact.phoneHref}
                className="min-h-[44px] w-full rounded bg-light-primary text-light-on-primary hover:bg-light-secondary transition-colors duration-state-change flex items-center justify-center gap-gutter-xs text-label-lg"
              >
                <Icon name="call" className="text-title-md" />
                Dial Now
              </a>
              <button
                type="button"
                onClick={() => handleCopy(selectedContact.phoneDisplay)}
                className="min-h-[44px] w-full rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface hover:bg-light-surface-container transition-colors duration-state-change flex items-center justify-center gap-gutter-xs text-label-md cursor-pointer"
              >
                <Icon name={copied ? 'check' : 'content_copy'} className="text-body-lg" />
                {copied ? 'Number Copied' : 'Copy Number'}
              </button>
              <button
                type="button"
                onClick={() => setSelectedContact(null)}
                className="min-h-[40px] w-full rounded text-body-md text-light-on-surface-variant hover:text-light-on-surface cursor-pointer"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </StudentShell>
  );
}
