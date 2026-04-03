import React, { useEffect, useState } from 'react';
import AgentStream from './components/AgentStream';
import SessionList from './components/SessionList';

const API = '';  // proxied via Vite to :8000

const styles = {
  app: {
    display: 'grid',
    gridTemplateColumns: '300px 1fr',
    gridTemplateRows: 'auto 1fr',
    height: '100vh',
    gap: '0',
  },
  header: {
    gridColumn: '1 / -1',
    padding: '14px 24px',
    borderBottom: '1px solid #30363d',
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    background: '#0d1117',
  },
  sidebar: {
    borderRight: '1px solid #30363d',
    padding: '16px',
    overflowY: 'auto',
    background: '#0d1117',
  },
  main: {
    padding: '24px',
    overflowY: 'auto',
    background: '#0d1117',
    display: 'flex',
    flexDirection: 'column',
    gap: '20px',
  },
  label: { fontSize: '11px', color: '#8b949e', marginBottom: '6px', display: 'block' },
  input: {
    width: '100%',
    background: '#161b22',
    border: '1px solid #30363d',
    borderRadius: '6px',
    color: '#e6edf3',
    padding: '8px 12px',
    fontSize: '13px',
    fontFamily: 'inherit',
    marginBottom: '12px',
  },
  button: {
    background: '#238636',
    color: '#fff',
    border: 'none',
    borderRadius: '6px',
    padding: '8px 20px',
    cursor: 'pointer',
    fontSize: '13px',
    fontWeight: 'bold',
  },
};

export default function App() {
  const [sessions,    setSessions]    = useState([]);
  const [selectedId,  setSelectedId]  = useState(null);
  const [testName,    setTestName]    = useState('');
  const [errorMsg,    setErrorMsg]    = useState('');
  const [stackTrace,  setStackTrace]  = useState('');
  const [platform,    setPlatform]    = useState('ios');
  const [loading,     setLoading]     = useState(false);

  // Poll sessions list every 2s
  useEffect(() => {
    const fetchSessions = async () => {
      try {
        const res = await fetch(`${API}/sessions`);
        const data = await res.json();
        setSessions(data);
      } catch (_) {}
    };
    fetchSessions();
    const id = setInterval(fetchSessions, 2000);
    return () => clearInterval(id);
  }, []);

  const handleRun = async () => {
    if (!testName || !errorMsg) return;
    setLoading(true);
    try {
      const res = await fetch(`${API}/run-agent`, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({
          test_name:     testName,
          error_message: errorMsg,
          stack_trace:   stackTrace || undefined,
          platform,
        }),
      });
      const data = await res.json();
      setSelectedId(data.session_id);
    } catch (e) {
      alert('Failed to start agent: ' + e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={styles.app}>
      {/* Header */}
      <header style={styles.header}>
        <span style={{ fontSize: '20px' }}>⚕</span>
        <span style={{ fontWeight: 'bold', fontSize: '15px' }}>Appium AI Agent</span>
        <span style={{ color: '#8b949e', fontSize: '12px', marginLeft: 'auto' }}>
          Claude-powered mobile test failure analysis
        </span>
      </header>

      {/* Sidebar — session list */}
      <aside style={styles.sidebar}>
        <div style={{ fontSize: '12px', color: '#8b949e', fontWeight: 'bold',
                      marginBottom: '12px', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
          Sessions
        </div>
        <SessionList
          sessions={sessions}
          selectedId={selectedId}
          onSelect={setSelectedId}
        />
      </aside>

      {/* Main content */}
      <main style={styles.main}>
        {/* Run form */}
        <section>
          <div style={{ fontSize: '13px', fontWeight: 'bold', marginBottom: '14px', color: '#e6edf3' }}>
            Analyze a failure
          </div>

          <label style={styles.label}>Test name</label>
          <input
            style={styles.input}
            value={testName}
            onChange={e => setTestName(e.target.value)}
            placeholder="e.g. LoginTest.testLoginWithValidCredentials"
          />

          <label style={styles.label}>Error message</label>
          <input
            style={styles.input}
            value={errorMsg}
            onChange={e => setErrorMsg(e.target.value)}
            placeholder="e.g. NoSuchElementException: Unable to locate element: login-button"
          />

          <label style={styles.label}>Stack trace (optional)</label>
          <textarea
            style={{ ...styles.input, height: '80px', resize: 'vertical' }}
            value={stackTrace}
            onChange={e => setStackTrace(e.target.value)}
            placeholder="Paste stack trace here..."
          />

          <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
            <select
              style={{ ...styles.input, width: 'auto', marginBottom: 0 }}
              value={platform}
              onChange={e => setPlatform(e.target.value)}
            >
              <option value="ios">iOS</option>
              <option value="android">Android</option>
            </select>
            <button
              style={{ ...styles.button, opacity: loading ? 0.6 : 1 }}
              onClick={handleRun}
              disabled={loading || !testName || !errorMsg}
            >
              {loading ? 'Starting...' : '▶ Run Agent'}
            </button>
          </div>
        </section>

        {/* Agent stream */}
        {selectedId && (
          <section>
            <div style={{ fontSize: '13px', fontWeight: 'bold', marginBottom: '10px', color: '#e6edf3' }}>
              Live reasoning
            </div>
            <AgentStream
              sessionId={selectedId}
              onComplete={() => {}}
            />
          </section>
        )}
      </main>
    </div>
  );
}
