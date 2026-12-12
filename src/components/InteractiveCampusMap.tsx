import { KeyboardEvent } from 'react';
import { getZoneById } from '../data/campusData';
import { ZoneId } from '../types';

interface InteractiveCampusMapProps {
  alertZoneId: ZoneId;
  selectedZoneId: ZoneId | null;
  onSelectZone: (zoneId: ZoneId | null) => void;
}

const MAP_BLOCKS: Array<{
  zoneId: ZoneId;
  label: string;
  subtitle: string;
  x: number;
  y: number;
}> = [
  { zoneId: 'block-a', label: 'BLOCK A', subtitle: 'Main Academic', x: 90, y: 82 },
  { zoneId: 'block-b', label: 'BLOCK B', subtitle: 'Science & Labs', x: 370, y: 36 },
  { zoneId: 'library', label: 'BLOCK C', subtitle: 'Library Wing', x: 650, y: 132 },
];

const BEACON_POINTS: Record<string, { x: number; y: number }> = {
  'block-a': { x: 170, y: 110 },
  'block-b': { x: 450, y: 64 },
  library: { x: 730, y: 160 },
};

export function InteractiveCampusMap({
  alertZoneId,
  selectedZoneId,
  onSelectZone,
}: InteractiveCampusMapProps) {
  const selectedZone = selectedZoneId ? getZoneById(selectedZoneId) : null;

  const selectWithKeyboard = (event: KeyboardEvent<SVGGElement>, zoneId: ZoneId) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      onSelectZone(zoneId);
    }
  };

  return (
    <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md overflow-hidden flex flex-col">
      <header className="px-gutter-md py-gutter-sm border-b border-light-outline-variant flex items-center justify-between gap-gutter-sm">
        <div className="flex flex-col">
          <h2 className="text-title-md text-light-on-surface">3D Connected Campus</h2>
          <span className="text-body-sm text-light-on-surface-variant">
            Select a block to inspect its emergency routing
          </span>
        </div>
      </header>

      <div className="relative bg-[#edf3fa] p-gutter-sm sm:p-gutter-md">
        <svg
          viewBox="0 0 900 360"
          className="w-full h-auto min-h-56 sm:min-h-72"
          role="img"
          aria-labelledby="campus-map-title campus-map-description"
        >
          <title id="campus-map-title">Interactive three-block campus map</title>
          <desc id="campus-map-description">
            Three connected isometric campus blocks. The active emergency route is animated in red.
          </desc>
          <defs>
            <linearGradient id="campus-ground" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stopColor="#f8fbff" />
              <stop offset="1" stopColor="#dce8f4" />
            </linearGradient>
            <linearGradient id="campus-top" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#dcecff" />
              <stop offset="1" stopColor="#b9d0e6" />
            </linearGradient>
            <linearGradient id="campus-face-left" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stopColor="#8eacc7" />
              <stop offset="1" stopColor="#6685a3" />
            </linearGradient>
            <linearGradient id="campus-face-right" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stopColor="#6b89a7" />
              <stop offset="1" stopColor="#496681" />
            </linearGradient>
            <filter id="campus-shadow" x="-30%" y="-30%" width="160%" height="180%">
              <feDropShadow dx="0" dy="10" stdDeviation="7" floodColor="#233c56" floodOpacity=".22" />
            </filter>
            <filter id="campus-glow" x="-100%" y="-100%" width="300%" height="300%">
              <feGaussianBlur stdDeviation="5" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          <rect width="900" height="360" rx="18" fill="url(#campus-ground)" />
          <g className="campus-map-grid" aria-hidden="true">
            <path d="M0 80H900M0 180H900M0 280H900M150 0V360M350 0V360M550 0V360M750 0V360" />
          </g>

          <g className="campus-map-route" aria-hidden="true">
            <path d="M170 122 C260 80 350 72 450 78 S635 112 730 170" />
            <path d="M170 122 C285 190 350 230 475 272 S650 260 730 170" />
            <path d="M450 78 C455 145 465 208 475 272" />
          </g>

          <g className="campus-map-nodes" aria-hidden="true">
            {[170, 450, 730].map((x, index) => {
              const y = [122, 78, 170][index];
              return <circle key={x} cx={x} cy={y} r="7" />;
            })}
          </g>

          {MAP_BLOCKS.map((block) => {
            const isActive = block.zoneId === alertZoneId;
            const isSelected = block.zoneId === selectedZoneId;
            const beacon = BEACON_POINTS[block.zoneId];

            return (
              <g
                key={block.zoneId}
                transform={`translate(${block.x} ${block.y})`}
                className={`campus-map-block ${isActive ? 'is-active' : ''} ${isSelected ? 'is-selected' : ''}`}
                role="button"
                tabIndex={0}
                aria-label={`${block.label}, ${block.subtitle}${isActive ? ', active alert' : ''}`}
                aria-pressed={isSelected}
                onClick={() => onSelectZone(block.zoneId)}
                onKeyDown={(event) => selectWithKeyboard(event, block.zoneId)}
              >
                <g filter="url(#campus-shadow)">
                  <polygon points="0,30 80,0 160,30 80,60" fill="url(#campus-top)" />
                  <polygon points="0,30 80,60 80,130 0,100" fill="url(#campus-face-left)" />
                  <polygon points="80,60 160,30 160,100 80,130" fill="url(#campus-face-right)" />
                  <path d="M80 60V130M0 30L80 60L160 30" fill="none" stroke="#34516d" strokeWidth="2" />
                </g>
                <text x="80" y="34" textAnchor="middle" className="campus-map-block-label">
                  {block.label}
                </text>
                <text x="80" y="153" textAnchor="middle" className="campus-map-block-subtitle">
                  {block.subtitle}
                </text>
                {isSelected && <ellipse cx="80" cy="136" rx="94" ry="15" className="campus-map-selection" />}
                {isActive && (
                  <g transform={`translate(${beacon.x - block.x - 80} ${beacon.y - block.y - 60})`} filter="url(#campus-glow)">
                    <circle r="17" className="campus-map-beacon-halo" />
                    <circle r="8" className="campus-map-beacon" />
                  </g>
                )}
              </g>
            );
          })}
        </svg>
      </div>

      <div className="p-gutter-md grid grid-cols-1 sm:grid-cols-3 gap-gutter-sm bg-light-surface-container-low">
        {MAP_BLOCKS.map((block) => {
          const isActive = block.zoneId === alertZoneId;
          const isSelected = block.zoneId === selectedZoneId;
          return (
            <button
              key={block.zoneId}
              type="button"
              onClick={() => onSelectZone(isSelected ? null : block.zoneId)}
              className={`text-left rounded-sm px-gutter-sm py-gutter-sm border transition-colors duration-state-change cursor-pointer ${
                isSelected
                  ? 'border-light-primary bg-light-surface-container-lowest'
                  : 'border-transparent hover:bg-light-surface-container-high/60'
              }`}
            >
              <span className={`text-label-md ${isActive ? 'text-on-fire-tint font-semibold' : 'text-light-on-surface'}`}>
                {block.label}
                {isActive ? ' · Alert' : ''}
              </span>
              <span className="block text-body-sm text-light-on-surface-variant">{block.subtitle}</span>
            </button>
          );
        })}
      </div>

      {selectedZone && (
        <div className="px-gutter-md py-gutter-sm border-t border-light-outline-variant bg-light-surface-container-lowest flex items-center justify-between gap-gutter-sm">
          <div className="flex flex-col">
            <span className="text-label-md text-light-on-surface">{selectedZone.fullName}</span>
            <span className="text-body-sm text-light-on-surface-variant">{selectedZone.routingNote}</span>
          </div>
          <button
            type="button"
            onClick={() => onSelectZone(null)}
            aria-label="Dismiss block info"
            className="p-1 text-light-on-surface-variant hover:text-light-on-surface cursor-pointer"
          >
            ×
          </button>
        </div>
      )}
    </section>
  );
}
