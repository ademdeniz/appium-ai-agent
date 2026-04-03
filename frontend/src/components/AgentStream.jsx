import React, { useEffect, useRef, useState } from 'react';

const TYPE_STYLES = {
  thought:     { color: '#79c0ff', icon: '🧠' },
  tool_call:   { color: '#d2a8ff', icon: '🔧' },
  tool_result: { color: '#7ee787', icon: '📦' },
  answer:      { color: '#ffa657', icon: '✅' },
  error:       { color: '#f85149', icon: '❌' },
  done:        { color: '#8b949e', icon: '🏁' },
};

function EventLine({ event }) {
  const style = TYPE_STYLES[event.type] ?? { color: '#e6edf3', icon: '•' };
  return (
    <div style={{ display: 'flex', gap: '8px', marginBottom: '6px', fontSize: '13px' }}>
      <span style={{ opacity: 0.5, fontSize: '11px', minWidth: '80px', paddingTop: '2px' }}>
        {new Date(event.timestamp).toLocaleTimeString()}
      </span>
      <span>{style.icon}</span>
      <span style={{ color: style.color, fontWeight: event.type === 'answer' ? 'bold' : 'normal' }}>
        {event.tool && <span style={{ opacity: 0.7 }}>[{event.tool}] </span>}
        {event.content}
      </span>
    </div>
  );
}

export default function AgentStream({ sessionId, onComplete }) {
  const [events, setEvents] = useState([]);
  const [status, setStatus] = useState('connecting');
  const bottomRef = useRef(null);

  useEffect(() => {
    if (!sessionId) return;

    setEvents([]);
    setStatus('connecting');

    const es = new EventSource(`/stream/${sessionId}`);

    es.onmessage = (e) => {
      const data = JSON.parse(e.data);
      if (data.type === 'done') {
        setStatus(data.status);
        es.close();
        onComplete?.(data.status);
      } else {
        setEvents(prev => [...prev, { ...data, timestamp: data.timestamp ?? new Date().toISOString() }]);
      }
    };

    es.onerror = () => {
      setStatus('error');
      es.close();
    };

    return () => es.close();
  }, [sessionId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [events]);

  const statusColor = {
    connecting: '#8b949e',
    running:    '#3fb950',
    completed:  '#ffa657',
    failed:     '#f85149',
    error:      '#f85149',
  }[status] ?? '#8b949e';

  return (
    <div style={{
      background: '#161b22',
      border: '1px solid #30363d',
      borderRadius: '8px',
      padding: '16px',
      height: '480px',
      overflowY: 'auto',
      display: 'flex',
      flexDirection: 'column',
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '12px' }}>
        <span style={{ fontSize: '12px', color: '#8b949e' }}>
          Agent stream — session {sessionId?.slice(0, 8)}
        </span>
        <span style={{ fontSize: '12px', color: statusColor, fontWeight: 'bold' }}>
          {status.toUpperCase()}
        </span>
      </div>

      {events.length === 0 && status === 'connecting' && (
        <div style={{ color: '#8b949e', fontSize: '13px' }}>Waiting for agent...</div>
      )}

      {events.map((event, i) => (
        <EventLine key={i} event={event} />
      ))}
      <div ref={bottomRef} />
    </div>
  );
}
