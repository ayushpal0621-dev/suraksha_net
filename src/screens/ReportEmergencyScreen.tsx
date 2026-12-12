import React, { useState } from 'react';
import { Icon } from '../components/Icon';
import { AppFooter, ConnectivityPill } from '../components/Shell';
import { CAMPUS_ZONES, CATEGORY_META, getZoneById } from '../data/campusData';
import { EmergencyCategory, ZoneId } from '../types';

interface ReportEmergencyScreenProps {
  isOnline: boolean;
  onToggleOnline: () => void;
  onBack: () => void;
  onSubmitReport: (payload: {
    category: EmergencyCategory;
    zoneId: ZoneId;
    description: string;
    photoDataUrl?: string;
    photoName?: string;
  }) => void;
}

const PRIMARY_CATEGORIES: EmergencyCategory[] = ['fire', 'medical', 'sos', 'security'];
const MAX_PHOTO_BYTES = 5 * 1024 * 1024;

export function ReportEmergencyScreen({
  isOnline,
  onToggleOnline,
  onBack,
  onSubmitReport,
}: ReportEmergencyScreenProps) {
  const [category, setCategory] = useState<EmergencyCategory>('fire');
  const [zoneId, setZoneId] = useState<ZoneId>('block-b');
  const [description, setDescription] = useState('');
  const [photoDataUrl, setPhotoDataUrl] = useState<string | undefined>(undefined);
  const [photoName, setPhotoName] = useState<string | undefined>(undefined);
  const [photoError, setPhotoError] = useState<string | null>(null);

  const selectedZone = getZoneById(zoneId);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!['image/jpeg', 'image/png'].includes(file.type)) {
      setPhotoError('Please choose a JPG or PNG image.');
      return;
    }
    if (file.size > MAX_PHOTO_BYTES) {
      setPhotoError('File exceeds the 5 MB limit. Please select a smaller photo.');
      return;
    }

    setPhotoError(null);
    setPhotoName(`${file.name} (${(file.size / 1024).toFixed(0)} KB)`);
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        setPhotoDataUrl(reader.result);
      }
    };
    reader.readAsDataURL(file);
  };

  const handleRemovePhoto = () => {
    setPhotoDataUrl(undefined);
    setPhotoName(undefined);
    setPhotoError(null);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmitReport({
      category,
      zoneId,
      description: description.trim(),
      photoDataUrl,
      photoName,
    });
  };

  const isConfidential = category === 'confidential';

  return (
    <div className="bg-light-background text-light-on-surface font-body min-h-screen flex flex-col justify-between">
      <div className="flex flex-col flex-1 w-full">
        {/* Contextual Back Header */}
        <header className="sticky top-0 z-20 bg-light-surface-container-lowest border-b border-light-outline-variant w-full">
          <div className="max-w-2xl mx-auto px-gutter-md py-gutter-sm flex items-center justify-between gap-gutter-sm">
            <button
              type="button"
              onClick={onBack}
              aria-label="Back to Student Dashboard"
              className="min-w-[44px] min-h-[44px] inline-flex items-center justify-center rounded text-light-on-surface hover:bg-light-surface-container transition-colors duration-state-change cursor-pointer"
            >
              <Icon name="arrow_back" className="text-title-lg" />
            </button>
            <h1 className="font-headline text-title-md text-light-on-surface">Report Emergency</h1>
            <ConnectivityPill isOnline={isOnline} onToggle={onToggleOnline} />
          </div>
        </header>

        <main className="flex-1 w-full max-w-2xl mx-auto px-gutter-lg py-gutter-lg flex flex-col gap-gutter-lg">
          <form className="flex flex-col gap-gutter-lg" onSubmit={handleSubmit}>
            {/* Category Selection */}
            <fieldset className="flex flex-col gap-gutter-sm">
              <legend className="text-label-lg text-light-on-surface mb-gutter-xs">
                1. Emergency Category *
              </legend>
              <div className="grid grid-cols-2 gap-gutter-sm">
                {PRIMARY_CATEGORIES.map((cat) => {
                  const meta = CATEGORY_META[cat];
                  const selected = category === cat;
                  return (
                    <button
                      key={cat}
                      type="button"
                      aria-pressed={selected}
                      onClick={() => setCategory(cat)}
                      className={`min-h-[56px] p-gutter-md rounded-md flex items-center gap-gutter-sm text-left transition-colors duration-state-change cursor-pointer ${
                        selected
                          ? meta.selectedCardClass
                          : 'border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface hover:border-light-outline'
                      }`}
                    >
                      <Icon
                        name={meta.icon}
                        className={`text-title-lg ${selected ? '' : meta.iconColorClass}`}
                      />
                      <span className="text-label-lg">{meta.fullLabel}</span>
                    </button>
                  );
                })}

                <button
                  type="button"
                  aria-pressed={isConfidential}
                  onClick={() => setCategory('confidential')}
                  className={`col-span-2 min-h-[52px] p-gutter-md rounded-md flex items-center justify-between gap-gutter-sm text-left transition-colors duration-state-change cursor-pointer ${
                    isConfidential
                      ? CATEGORY_META.confidential.selectedCardClass
                      : 'border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface hover:border-light-outline'
                  }`}
                >
                  <div className="flex items-center gap-gutter-sm">
                    <Icon
                      name="lock"
                      className={`text-title-lg ${isConfidential ? '' : 'text-confidential'}`}
                    />
                    <span className="text-label-lg">Confidential Report</span>
                  </div>
                  <span
                    className={`text-body-sm ${
                      isConfidential ? 'text-on-confidential-tint' : 'text-light-on-surface-variant'
                    }`}
                  >
                    Admin &amp; designated only
                  </span>
                </button>
              </div>
            </fieldset>

            {/* Zone Selector */}
            <label className="flex flex-col gap-gutter-xs">
              <span className="text-label-lg text-light-on-surface">2. Campus Zone *</span>
              <select
                value={zoneId}
                onChange={(e) => setZoneId(e.target.value as ZoneId)}
                className="min-h-[44px] px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface text-body-md focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none"
              >
                {CAMPUS_ZONES.map((z) => (
                  <option key={z.id} value={z.id}>
                    {z.fullName}
                  </option>
                ))}
              </select>
              <span className="text-body-sm text-light-on-surface-variant">
                {isConfidential
                  ? `Restricted routing: visible only to Campus Admin & designated officers (Zone tag: ${selectedZone.shortName}).`
                  : selectedZone.routingNote}
              </span>
            </label>

            {/* Optional Description */}
            <label className="flex flex-col gap-gutter-xs">
              <span className="text-label-lg text-light-on-surface">
                3. What is happening? (Optional)
              </span>
              <textarea
                rows={3}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Floor, room number, or immediate hazard details..."
                className="px-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface text-body-md focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none resize-y"
              />
            </label>

            {/* Optional Photo Evidence */}
            <div className="flex flex-col gap-gutter-xs">
              <span className="text-label-lg text-light-on-surface">4. Attach Photo (Optional)</span>
              {!photoDataUrl ? (
                <label className="min-h-[56px] p-gutter-md rounded-md border border-dashed border-light-outline bg-light-surface-container-low hover:bg-light-surface-container transition-colors duration-state-change flex items-center justify-center gap-gutter-sm cursor-pointer">
                  <Icon name="add_a_photo" className="text-light-primary text-title-lg" />
                  <span className="text-label-md text-light-primary">
                    Select JPG or PNG (Max 5 MB)
                  </span>
                  <input
                    type="file"
                    accept="image/png,image/jpeg"
                    onChange={handleFileChange}
                    className="sr-only"
                  />
                </label>
              ) : (
                <div className="rounded-md border border-light-outline-variant bg-light-surface-container-lowest overflow-hidden">
                  <img
                    src={photoDataUrl}
                    alt="Attached incident evidence preview"
                    className="w-full max-h-48 object-cover"
                  />
                  <div className="px-gutter-md py-gutter-sm flex items-center justify-between gap-gutter-sm border-t border-light-outline-variant">
                    <span className="text-body-sm text-light-on-surface truncate">{photoName}</span>
                    <button
                      type="button"
                      onClick={handleRemovePhoto}
                      className="text-label-sm text-emergency hover:underline shrink-0 cursor-pointer"
                    >
                      Remove
                    </button>
                  </div>
                </div>
              )}
              {photoError && (
                <span role="alert" className="text-body-sm text-emergency">
                  {photoError}
                </span>
              )}
            </div>

            {/* Honest Offline Fallback Notice */}
            <div
              className={`p-gutter-md rounded-md border flex items-start gap-gutter-sm ${
                isOnline
                  ? 'bg-light-surface-container border-light-outline-variant text-light-on-surface'
                  : 'bg-warning-tint border-warning text-on-warning-tint'
              }`}
            >
              <Icon
                name={isOnline ? 'offline_pin' : 'wifi_off'}
                className="text-title-md shrink-0"
              />
              <p className="text-body-sm">
                {isOnline
                  ? 'If your connection drops, this report will be saved locally and queued for sync—it will not reach responders until confirmed online.'
                  : 'You are currently offline. Submitting will save this report locally with an idempotency key—it will not reach responders until connectivity returns.'}
              </p>
            </div>

            {/* Submit */}
            <button
              type="submit"
              className="w-full min-h-[52px] px-gutter-xl py-gutter-md rounded bg-emergency text-on-emergency hover:opacity-95 transition-opacity duration-state-change flex items-center justify-center gap-gutter-sm cursor-pointer"
            >
              <Icon name={isOnline ? 'send' : 'save'} className="text-title-lg" />
              <span className="text-label-lg">
                {isOnline ? 'Submit Emergency Report' : 'Save to Offline Queue'}
              </span>
            </button>
          </form>
        </main>
      </div>

      <AppFooter variant="light-low" />
    </div>
  );
}
