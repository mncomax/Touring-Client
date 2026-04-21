'use client';

import { MapPin, Route, Shield, CalendarDays } from 'lucide-react';

export interface LayerVisibility {
  shows: boolean;
  route: boolean;
  radius: boolean;
  events: boolean;
}

interface MapControlsProps {
  visibility: LayerVisibility;
  onToggle: (layer: keyof LayerVisibility) => void;
  className?: string;
}

interface ControlItem {
  key: keyof LayerVisibility;
  label: string;
  Icon: React.ComponentType<{ size?: number; className?: string }>;
  activeColor: string;
}

const CONTROLS: ControlItem[] = [
  { key: 'shows', label: 'Shows', Icon: MapPin, activeColor: '#FFC233' },
  { key: 'route', label: 'Route', Icon: Route, activeColor: '#FFC233' },
  { key: 'radius', label: 'Sperrzonen', Icon: Shield, activeColor: '#FF5C5C' },
  { key: 'events', label: 'Ext. Events', Icon: CalendarDays, activeColor: '#A855F7' },
];

export function MapControls({ visibility, onToggle, className = '' }: MapControlsProps) {
  return (
    <div
      className={className}
      style={{
        background: 'rgba(20, 20, 23, 0.92)',
        border: '1px solid #26262C',
        borderRadius: '10px',
        padding: '8px',
        backdropFilter: 'blur(8px)',
        display: 'flex',
        flexDirection: 'column',
        gap: '2px',
        minWidth: '148px',
      }}
    >
      {CONTROLS.map(({ key, label, Icon, activeColor }) => {
        const active = visibility[key];
        return (
          <button
            key={key}
            onClick={() => onToggle(key)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '6px 8px',
              borderRadius: '6px',
              border: 'none',
              background: active ? 'rgba(255, 255, 255, 0.06)' : 'transparent',
              cursor: 'pointer',
              width: '100%',
              textAlign: 'left',
              transition: 'background 0.15s',
            }}
            title={active ? `${label} ausblenden` : `${label} einblenden`}
          >
            {/* Custom Checkbox */}
            <span
              style={{
                width: '14px',
                height: '14px',
                borderRadius: '3px',
                border: `2px solid ${active ? activeColor : '#6F6F78'}`,
                background: active ? activeColor : 'transparent',
                flexShrink: 0,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                transition: 'all 0.15s',
              }}
            >
              {active && (
                <svg width="8" height="8" viewBox="0 0 8 8" fill="none">
                  <polyline points="1,4 3,6 7,2" stroke="#0A0A0B" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              )}
            </span>

            <Icon
              size={13}
              style={{ color: active ? activeColor : '#6F6F78', flexShrink: 0, transition: 'color 0.15s' }}
            />

            <span
              style={{
                fontSize: '12px',
                fontWeight: 500,
                color: active ? '#F5F5F7' : '#6F6F78',
                transition: 'color 0.15s',
              }}
            >
              {label}
            </span>
          </button>
        );
      })}
    </div>
  );
}
