interface LegendItem {
  color: string;
  shape: 'circle' | 'diamond';
  label: string;
}

const LEGEND_ITEMS: LegendItem[] = [
  { color: '#FFC233', shape: 'circle', label: 'Wochenend-Show' },
  { color: '#6F6F78', shape: 'circle', label: 'Werktags-Show' },
  { color: '#F5F5F7', shape: 'circle', label: 'Fixe Show' },
  { color: '#A855F7', shape: 'diamond', label: 'Ext. Event' },
  { color: '#FF5C5C', shape: 'circle', label: 'Sperrzone' },
];

interface MapLegendProps {
  className?: string;
}

export function MapLegend({ className = '' }: MapLegendProps) {
  return (
    <div
      className={className}
      style={{
        background: 'rgba(20, 20, 23, 0.88)',
        border: '1px solid #26262C',
        borderRadius: '8px',
        padding: '8px 10px',
        backdropFilter: 'blur(8px)',
        display: 'flex',
        flexDirection: 'column',
        gap: '5px',
      }}
    >
      {LEGEND_ITEMS.map(item => (
        <div key={item.label} style={{ display: 'flex', alignItems: 'center', gap: '7px' }}>
          {item.shape === 'circle' ? (
            <span
              style={{
                width: '10px',
                height: '10px',
                borderRadius: '50%',
                background: item.color,
                border: '1.5px solid #0A0A0B',
                flexShrink: 0,
              }}
            />
          ) : (
            <svg width="10" height="10" viewBox="0 0 10 10" style={{ flexShrink: 0 }}>
              <polygon points="5,0 10,5 5,10 0,5" fill={item.color} stroke="#0A0A0B" strokeWidth="1" />
            </svg>
          )}
          <span style={{ fontSize: '11px', color: '#A8A8B0', whiteSpace: 'nowrap' }}>{item.label}</span>
        </div>
      ))}
    </div>
  );
}
