import React, { useState } from 'react';
import { Icon } from '../components/Icon';
import { AppFooter } from '../components/Shell';
import { DEMO_USERS } from '../data/campusData';
import { DemoUser } from '../types';

interface LoginScreenProps {
  onLogin: (user: DemoUser) => void;
}

export function LoginScreen({ onLogin }: LoginScreenProps) {
  const [email, setEmail] = useState('student@suraksha.demo');
  const [password, setPassword] = useState('Demo@1234');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const normalizedEmail = email.trim().toLowerCase();
    if (!normalizedEmail || !normalizedEmail.includes('@')) {
      setError('Please enter a valid campus email address.');
      return;
    }
    if (!password) {
      setError('Please enter the demo password (Demo@1234).');
      return;
    }

    const matched = DEMO_USERS.find((u) => u.email.toLowerCase() === normalizedEmail);
    if (matched) {
      if (password !== 'Demo@1234') {
        setError('Incorrect demo password. Use Demo@1234 for quick-fill accounts.');
        return;
      }
      setError(null);
      onLogin(matched);
      return;
    }

    // Allow custom demo email sign-in routed as Student preview
    const namePart = normalizedEmail.split('@')[0].replace(/[._-]+/g, ' ');
    const displayName = namePart.replace(/\b\w/g, (c) => c.toUpperCase()) || 'Campus Student';
    setError(null);
    onLogin({
      id: `usr-custom-${normalizedEmail}`,
      name: displayName,
      email: normalizedEmail,
      role: 'student',
      roleLabel: 'Student',
      zone: 'Block B',
      icon: 'school',
    });
  };

  const handleQuickFill = (user: DemoUser) => {
    setEmail(user.email);
    setPassword('Demo@1234');
    setError(null);
  };

  return (
    <div className="bg-dark-background text-dark-on-surface font-body min-h-screen flex flex-col justify-between">
      <main className="relative flex-1 flex items-center justify-center p-gutter-xl overflow-hidden">
        <div className="relative z-10 w-full max-w-5xl grid grid-cols-1 lg:grid-cols-12 gap-gutter-xl items-center">
          {/* Left Brand & Campus Context */}
          <section className="lg:col-span-6 flex flex-col gap-gutter-lg p-gutter-lg bg-dark-background/80 rounded-lg border border-dark-outline-variant">
            <div className="flex items-center gap-gutter-sm">
              <div className="w-10 h-10 rounded bg-emergency flex items-center justify-center text-on-emergency">
                <Icon name="shield_with_heart" className="text-headline-md" />
              </div>
              <span className="font-headline text-headline-md text-dark-on-surface tracking-tight">
                SURAKSHA NET
              </span>
            </div>
            <h1 className="font-headline text-display-lg-mobile lg:text-display-lg text-dark-on-surface text-balance">
              The Right Alert. The Right People. At The Right Time.
            </h1>
            <p className="text-body-lg text-dark-on-surface-variant text-pretty">
              Campus emergency reporting and coordinated response across Block A, Block B, Library,
              Hostel, Canteen, and Playground.
            </p>
            <div className="grid grid-cols-3 gap-gutter-sm pt-gutter-sm">
              <div className="p-gutter-sm rounded bg-dark-surface border border-dark-outline-variant">
                <span className="text-label-sm text-dark-on-surface-variant block">Active Zones</span>
                <span className="text-title-md text-dark-on-surface tabular-nums">6 Zones</span>
              </div>
              <div className="p-gutter-sm rounded bg-dark-surface border border-dark-outline-variant">
                <span className="text-label-sm text-dark-on-surface-variant block">Routing</span>
                <span className="text-title-md text-dark-on-surface">Zone-Aware</span>
              </div>
              <div className="p-gutter-sm rounded bg-dark-surface border border-dark-outline-variant">
                <span className="text-label-sm text-dark-on-surface-variant block">Offline Queue</span>
                <span className="text-title-md text-dark-on-surface">Local Sync</span>
              </div>
            </div>
          </section>

          {/* Right Liquid-Glass Login Card */}
          <section className="lg:col-span-6 bg-light-surface-container-lowest/90 backdrop-blur-[20px] border border-light-on-primary rounded-xl p-gutter-xl shadow-lg text-light-on-surface flex flex-col gap-gutter-lg">
            <header className="flex flex-col gap-gutter-xs">
              <div className="flex items-center justify-between gap-gutter-sm">
                <h2 className="font-headline text-headline-md text-light-on-surface">
                  Sign In to Campus Portal
                </h2>
                <span className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full bg-warning-tint text-on-warning-tint shrink-0">
                  <Icon name="info" className="text-body-sm" />
                  <span className="text-label-sm">DEMO</span>
                </span>
              </div>
              <p className="text-body-sm text-light-on-surface">
                Select a demo role below or enter credentials to preview role-routed views.
              </p>
            </header>

            <form className="flex flex-col gap-gutter-md" onSubmit={handleSubmit} noValidate>
              {error && (
                <div
                  role="alert"
                  className="p-gutter-sm rounded bg-emergency-tint border border-emergency text-on-emergency-tint text-body-sm flex items-center gap-gutter-xs"
                >
                  <Icon name="error" className="text-title-md shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              <label className="flex flex-col gap-gutter-xs">
                <span className="text-label-md text-light-on-surface">Campus Email</span>
                <input
                  id="emailInput"
                  type="email"
                  value={email}
                  onChange={(e) => {
                    setEmail(e.target.value);
                    if (error) setError(null);
                  }}
                  className="min-h-[44px] px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface text-body-md focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none"
                  required
                />
              </label>

              <label className="flex flex-col gap-gutter-xs">
                <span className="text-label-md text-light-on-surface">Password</span>
                <div className="relative flex items-center">
                  <input
                    id="passwordInput"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => {
                      setPassword(e.target.value);
                      if (error) setError(null);
                    }}
                    className="w-full min-h-[44px] pl-gutter-md pr-12 py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface text-body-md focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label="Show or hide password"
                    className="absolute right-1 min-w-[44px] min-h-[44px] inline-flex items-center justify-center text-light-on-surface-variant hover:text-light-on-surface cursor-pointer"
                  >
                    <Icon name={showPassword ? 'visibility_off' : 'visibility'} className="text-title-md" />
                  </button>
                </div>
              </label>

              <button
                type="submit"
                className="min-h-[44px] w-full rounded bg-light-primary text-light-on-primary hover:bg-light-secondary transition-colors duration-state-change flex items-center justify-center gap-gutter-sm cursor-pointer"
              >
                <Icon name="login" className="text-title-md" />
                <span className="text-label-lg">Sign In to Role Dashboard</span>
              </button>
            </form>

            {/* Demo Account Quick-Fill */}
            <div className="pt-gutter-md border-t border-light-outline-variant flex flex-col gap-gutter-sm">
              <span className="text-label-sm text-light-on-surface uppercase tracking-wide">
                Quick-Fill Demo Accounts (Password: Demo@1234)
              </span>
              <div className="grid grid-cols-2 gap-gutter-sm">
                {DEMO_USERS.map((demo) => {
                  const isSelected = email.trim().toLowerCase() === demo.email.toLowerCase();
                  return (
                    <button
                      key={demo.id}
                      type="button"
                      onClick={() => handleQuickFill(demo)}
                      className={`min-h-[44px] px-gutter-md py-gutter-xs rounded text-left flex items-center justify-between transition-colors duration-state-change cursor-pointer ${
                        isSelected
                          ? 'border-2 border-light-primary bg-light-surface-container'
                          : 'border border-light-outline-variant bg-light-surface-container-lowest hover:bg-light-surface-container'
                      }`}
                    >
                      <span className="text-label-md text-light-on-surface">{demo.roleLabel}</span>
                      <Icon
                        name={demo.icon}
                        className={`text-body-md ${
                          isSelected ? 'text-light-primary' : 'text-light-on-surface-variant'
                        }`}
                      />
                    </button>
                  );
                })}
              </div>
              <p className="text-body-sm text-light-on-surface">
                Notice: Frontend route guards are for demo UX only; backend API enforces real
                permissions.
              </p>
            </div>
          </section>
        </div>
      </main>

      <AppFooter variant="dark" />
    </div>
  );
}
