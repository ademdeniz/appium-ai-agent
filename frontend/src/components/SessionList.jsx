import React from 'react';

const STATUS_COLOR = {
  pending:   '#8b949e',
  running:   '#3fb950',
  completed: '#ffa657',
  failed:    '#f85149',
};

export default function SessionList({ sessions, selectedId, onSelect }) {
  if (!sessions.length) {
    return (
      <div style={{ color: '#8b949e', fontSize: '13px', padding: '12px' }}>
        No sessions yet. Run a test to get started.
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
      {sessions.map(s => (
        <div
          key={s.id}
          onClick={() => onSelect(s.id)}
          style={{
            padding: '10px 14px',
            background:   s.id === selectedId ? '#1f2937' : '#161b22',
            border:       `1px solid ${s.id === selectedId ? '#388bfd' : '#30363d'}`,
            borderRadius: '6px',
            cursor:       'pointer',
            transition:   'border-color 0.15s',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
            <span style={{ fontSize: '13px', fontWeight: 'bold', color: '#e6edf3' }}>
              {s.test_name}
            </span>
            <span style={{ fontSize: '11px', color: STATUS_COLOR[s.status] ?? '#8b949e', fontWeight: 'bold' }}>
              {s.status.toUpperCase()}
            </span>
          </div>
          <div style={{ fontSize: '11px', color: '#8b949e' }}>
            {s.platform} · {s.event_count} events · {new Date(s.created_at).toLocaleTimeString()}
          </div>
        </div>
      ))}
    </div>
  );
}
