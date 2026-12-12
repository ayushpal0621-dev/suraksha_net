import { useMemo, useState } from 'react';
import { Icon } from '../components/Icon';
import { StudentShell } from '../components/Shell';
import { CAMPUS_ZONES, CATEGORY_META, getZoneById, STATUS_META } from '../data/campusData';
import {
  AppRoute,
  DemoUser,
  EmergencyCategory,
  IncidentReport,
  ReportStatus,
  ZoneId,
} from '../types';

interface MyReportsScreenProps {
  user: DemoUser;
  isOnline: boolean;
  reports: IncidentReport[];
  unreadAlertCount: number;
  offlineQueueCount: number;
  onToggleOnline: () => void;
  onNavigate: (route: AppRoute) => void;
  onSignOut: () => void;
  onResetDemo: () => void;
}

type FilterPanel = 'category' | 'zone' | 'status' | 'date' | null;

export function MyReportsScreen({
  user,
  isOnline,
  reports,
  unreadAlertCount,
  offlineQueueCount,
  onToggleOnline,
  onNavigate,
  onSignOut,
  onResetDemo,
}: MyReportsScreenProps) {
  const [query, setQuery] = useState('');
  const [openPanel, setOpenPanel] = useState<FilterPanel>(null);
  const [selectedCategory, setSelectedCategory] = useState<EmergencyCategory | 'all'>('all');
  const [selectedZone, setSelectedZone] = useState<ZoneId | 'all'>('all');
  const [selectedStatus, setSelectedStatus] = useState<ReportStatus | 'all'>('all');
  const [sortOrder, setSortOrder] = useState<'newest' | 'oldest'>('newest');

  const hasFilters =
    query.trim().length > 0 ||
    selectedCategory !== 'all' ||
    selectedZone !== 'all' ||
    selectedStatus !== 'all' ||
    sortOrder !== 'newest';

  const resetFilters = () => {
    setQuery('');
    setSelectedCategory('all');
    setSelectedZone('all');
    setSelectedStatus('all');
    setSortOrder('newest');
    setOpenPanel(null);
  };

  const filteredReports = useMemo(() => {
    const q = query.trim().toLowerCase();
    return [...reports]
      .filter((r) => {
        if (selectedCategory !== 'all' && r.category !== selectedCategory) return false;
        if (selectedZone !== 'all' && r.zoneId !== selectedZone) return false;
        if (selectedStatus !== 'all' && r.status !== selectedStatus) return false;
        if (q) {
          const hay = `${r.id} ${r.title} ${r.zoneLabel} ${r.category} ${r.status}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      })
      .sort((a, b) =>
        sortOrder === 'newest' ? b.createdAtMs - a.createdAtMs : a.createdAtMs - b.createdAtMs
      );
  }, [reports, query, selectedCategory, selectedZone, selectedStatus, sortOrder]);

  const togglePanel = (panel: FilterPanel) => {
    setOpenPanel((prev) => (prev === panel ? null : panel));
  };

  const chipClass = (active: boolean) =>
    active
      ? 'min-h-[36px] px-gutter-md rounded-full bg-light-primary text-light-on-primary cursor-pointer transition-colors duration-state-change inline-flex items-center gap-gutter-xs'
      : 'min-h-[36px] px-gutter-md rounded-full border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface hover:border-light-outline cursor-pointer transition-colors duration-state-change inline-flex items-center gap-gutter-xs';

  return (
    <StudentShell
      activeTab="reports"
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
        <div className="flex items-center justify-between">
          <h1 className="font-headline text-headline-lg text-light-on-surface">My Reports</h1>
          <span className="text-label-md text-light-on-surface-variant tabular-nums">
            {filteredReports.length} {filteredReports.length === 1 ? 'report' : 'reports'}
          </span>
        </div>

        {/* Search & Filters */}
        <div className="flex flex-col gap-gutter-sm">
          <div className="relative flex items-center">
            <Icon
              name="search"
              className="text-light-on-surface-variant absolute left-3 text-title-md pointer-events-none"
            />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search by reference ID or zone..."
              className="w-full min-h-[44px] pl-10 pr-gutter-md py-gutter-sm rounded border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface text-body-md focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none"
            />
          </div>

          <div className="flex flex-wrap gap-gutter-xs">
            <button type="button" onClick={resetFilters} className={chipClass(!hasFilters && openPanel === null)}>
              <span className="text-label-sm">All</span>
            </button>
            <button
              type="button"
              onClick={() => togglePanel('category')}
              className={chipClass(selectedCategory !== 'all' || openPanel === 'category')}
            >
              <span className="text-label-sm">
                {selectedCategory === 'all' ? 'Category' : CATEGORY_META[selectedCategory].label}
              </span>
            </button>
            <button
              type="button"
              onClick={() => togglePanel('zone')}
              className={chipClass(selectedZone !== 'all' || openPanel === 'zone')}
            >
              <span className="text-label-sm">
                {selectedZone === 'all' ? 'Zone' : getZoneById(selectedZone).shortName}
              </span>
            </button>
            <button
              type="button"
              onClick={() => togglePanel('status')}
              className={chipClass(selectedStatus !== 'all' || openPanel === 'status')}
            >
              <span className="text-label-sm">
                {selectedStatus === 'all' ? 'Status' : STATUS_META[selectedStatus].shortLabel}
              </span>
            </button>
            <button
              type="button"
              onClick={() => togglePanel('date')}
              className={chipClass(sortOrder !== 'newest' || openPanel === 'date')}
            >
              <span className="text-label-sm">
                {sortOrder === 'newest' ? 'Date' : 'Oldest First'}
              </span>
            </button>
          </div>

          {/* Contextual Sub-Filter Row */}
          {openPanel && (
            <div className="p-gutter-sm rounded-md bg-light-surface-container-lowest border border-light-outline-variant flex flex-wrap gap-gutter-xs">
              {openPanel === 'category' && (
                <>
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedCategory('all');
                      setOpenPanel(null);
                    }}
                    className={chipClass(selectedCategory === 'all')}
                  >
                    <span className="text-label-sm">Any Category</span>
                  </button>
                  {(Object.keys(CATEGORY_META) as EmergencyCategory[]).map((cat) => (
                    <button
                      key={cat}
                      type="button"
                      onClick={() => {
                        setSelectedCategory(cat);
                        setOpenPanel(null);
                      }}
                      className={chipClass(selectedCategory === cat)}
                    >
                      <span className="text-label-sm">{CATEGORY_META[cat].label}</span>
                    </button>
                  ))}
                </>
              )}

              {openPanel === 'zone' && (
                <>
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedZone('all');
                      setOpenPanel(null);
                    }}
                    className={chipClass(selectedZone === 'all')}
                  >
                    <span className="text-label-sm">Any Zone</span>
                  </button>
                  {CAMPUS_ZONES.map((z) => (
                    <button
                      key={z.id}
                      type="button"
                      onClick={() => {
                        setSelectedZone(z.id);
                        setOpenPanel(null);
                      }}
                      className={chipClass(selectedZone === z.id)}
                    >
                      <span className="text-label-sm">{z.shortName}</span>
                    </button>
                  ))}
                </>
              )}

              {openPanel === 'status' && (
                <>
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedStatus('all');
                      setOpenPanel(null);
                    }}
                    className={chipClass(selectedStatus === 'all')}
                  >
                    <span className="text-label-sm">Any Status</span>
                  </button>
                  {(Object.keys(STATUS_META) as ReportStatus[]).map((st) => (
                    <button
                      key={st}
                      type="button"
                      onClick={() => {
                        setSelectedStatus(st);
                        setOpenPanel(null);
                      }}
                      className={chipClass(selectedStatus === st)}
                    >
                      <span className="text-label-sm">{STATUS_META[st].label}</span>
                    </button>
                  ))}
                </>
              )}

              {openPanel === 'date' && (
                <>
                  <button
                    type="button"
                    onClick={() => {
                      setSortOrder('newest');
                      setOpenPanel(null);
                    }}
                    className={chipClass(sortOrder === 'newest')}
                  >
                    <span className="text-label-sm">Newest First</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setSortOrder('oldest');
                      setOpenPanel(null);
                    }}
                    className={chipClass(sortOrder === 'oldest')}
                  >
                    <span className="text-label-sm">Oldest First</span>
                  </button>
                </>
              )}
            </div>
          )}
        </div>

        {/* Own Reports List */}
        {filteredReports.length === 0 ? (
          <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-xl text-center flex flex-col items-center gap-gutter-sm">
            <Icon name="search_off" className="text-headline-lg text-light-on-surface-variant" />
            <h2 className="text-title-md text-light-on-surface">No matching reports</h2>
            <p className="text-body-sm text-light-on-surface-variant">
              Adjust your search text or active filters to view submitted reports.
            </p>
            <button
              type="button"
              onClick={resetFilters}
              className="mt-gutter-xs min-h-[40px] px-gutter-lg rounded bg-light-primary text-light-on-primary text-label-md cursor-pointer"
            >
              Clear Filters
            </button>
          </section>
        ) : (
          <section className="flex flex-col gap-gutter-md">
            {filteredReports.map((report) => {
              const catMeta = CATEGORY_META[report.category];
              const statusMeta = STATUS_META[report.status];
              const zone = getZoneById(report.zoneId);

              return (
                <button
                  key={report.id}
                  type="button"
                  onClick={() => onNavigate({ screen: 'report-detail', reportId: report.id })}
                  className="w-full text-left bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-md shadow-sm flex flex-col gap-gutter-sm hover:border-light-primary transition-colors duration-state-change cursor-pointer"
                >
                  <div className="flex items-center justify-between gap-gutter-sm w-full">
                    <span className="font-mono text-mono-md text-light-on-surface-variant tabular-nums">
                      {report.id}
                    </span>
                    <span
                      className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full shrink-0 ${statusMeta.pillClass}`}
                    >
                      <Icon name={statusMeta.icon} className="text-body-sm" />
                      <span className="text-label-sm">{statusMeta.label}</span>
                    </span>
                  </div>
                  <h2 className="text-title-md text-light-on-surface">{report.title}</h2>
                  <div className="flex items-center justify-between pt-gutter-xs border-t border-light-outline-variant w-full gap-gutter-sm">
                    <span
                      className={`inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-full ${catMeta.pillClass}`}
                    >
                      <Icon name={catMeta.icon} className="text-body-sm" />
                      <span className="text-label-sm">
                        {catMeta.label} · {zone.shortName}
                      </span>
                    </span>
                    <span className="text-body-sm text-light-on-surface-variant tabular-nums shrink-0">
                      {report.submittedAt}
                    </span>
                  </div>
                </button>
              );
            })}
          </section>
        )}

        {/* Quick access to Offline Pending Queue */}
        {offlineQueueCount > 0 && (
          <button
            type="button"
            onClick={() => onNavigate({ screen: 'offline-queue' })}
            className="w-full p-gutter-md rounded-md bg-light-surface-container-low border border-light-outline-variant hover:border-warning flex items-center justify-between gap-gutter-sm transition-colors duration-state-change text-left cursor-pointer"
          >
            <div className="flex items-center gap-gutter-sm">
              <span className="w-8 h-8 rounded-full bg-warning-tint text-on-warning-tint flex items-center justify-center shrink-0">
                <Icon name="schedule" className="text-body-md" />
              </span>
              <div className="flex flex-col">
                <span className="text-label-lg text-light-on-surface">Offline Pending Queue</span>
                <span className="text-body-sm text-light-on-surface-variant">
                  {offlineQueueCount} locally saved report{offlineQueueCount === 1 ? '' : 's'} not
                  yet synced
                </span>
              </div>
            </div>
            <Icon name="chevron_right" className="text-title-lg text-light-on-surface-variant" />
          </button>
        )}
      </div>
    </StudentShell>
  );
}
