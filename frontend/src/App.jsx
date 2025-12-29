import { useState, useEffect } from 'react';
import { fetchIssues, fetchIssue, fetchIssueEvents, fetchHealth } from './api';

// Status badge colors
const statusColors = {
  open: 'bg-red-500/20 text-red-400 border-red-500/30',
  resolved: 'bg-green-500/20 text-green-400 border-green-500/30',
  ignored: 'bg-gray-500/20 text-gray-400 border-gray-500/30',
};

// Level badge colors
const levelColors = {
  error: 'bg-red-600',
  fatal: 'bg-purple-600',
  warn: 'bg-yellow-600',
};

function formatDate(dateStr) {
  const date = new Date(dateStr);
  const now = new Date();
  const diff = now - date;
  
  if (diff < 60000) return 'just now';
  if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
  if (diff < 604800000) return `${Math.floor(diff / 86400000)}d ago`;
  
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

function IssueCard({ issue, onClick, isSelected }) {
  return (
    <div
      onClick={() => onClick(issue)}
      className={`
        p-4 border-b border-slate-800 cursor-pointer transition-all duration-200
        hover:bg-slate-800/50
        ${isSelected ? 'bg-slate-800/70 border-l-2 border-l-red-500' : ''}
      `}
    >
      <div className="flex items-start gap-3">
        <div className={`w-2 h-2 rounded-full mt-2 ${levelColors[issue.level]}`} />
        <div className="flex-1 min-w-0">
          <h3 className="text-slate-200 font-medium truncate text-sm">
            {issue.title}
          </h3>
          <div className="flex items-center gap-3 mt-2 text-xs text-slate-500">
            <span className={`px-2 py-0.5 rounded border ${statusColors[issue.status]}`}>
              {issue.status}
            </span>
            <span className="flex items-center gap-1">
              <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              {formatDate(issue.last_seen)}
            </span>
            <span className="flex items-center gap-1 text-slate-400">
              <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
              </svg>
              {issue.count}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

function IssueDetail({ issue, events, loading }) {
  if (!issue) {
    return (
      <div className="flex-1 flex items-center justify-center text-slate-600">
        <div className="text-center">
          <svg className="w-16 h-16 mx-auto mb-4 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
          </svg>
          <p>Select an issue to view details</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-auto">
      {/* Header */}
      <div className="p-6 border-b border-slate-800 bg-slate-900/50">
        <div className="flex items-start gap-3">
          <div className={`w-3 h-3 rounded-full mt-1.5 ${levelColors[issue.level]} pulse-glow`} />
          <div>
            <h2 className="text-xl font-semibold text-slate-100">{issue.title}</h2>
            <div className="flex items-center gap-4 mt-3 text-sm text-slate-500">
              <span className={`px-2 py-1 rounded border ${statusColors[issue.status]}`}>
                {issue.status}
              </span>
              <span>First seen: {formatDate(issue.first_seen)}</span>
              <span>Last seen: {formatDate(issue.last_seen)}</span>
              <span className="text-slate-300 font-medium">{issue.count} occurrences</span>
            </div>
          </div>
        </div>
      </div>

      {/* Fingerprint */}
      <div className="p-4 border-b border-slate-800">
        <span className="text-xs text-slate-600">Fingerprint:</span>
        <code className="ml-2 text-xs text-slate-500 font-mono">{issue.fingerprint}</code>
      </div>

      {/* Events */}
      <div className="p-6">
        <h3 className="text-sm font-medium text-slate-400 mb-4">Recent Events</h3>
        
        {loading ? (
          <div className="flex items-center justify-center py-8">
            <div className="w-6 h-6 border-2 border-red-500 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : events.length === 0 ? (
          <p className="text-slate-600 text-sm">No events found</p>
        ) : (
          <div className="space-y-4">
            {events.map((event, idx) => (
              <div
                key={event.id}
                className="bg-slate-800/50 rounded-lg p-4 animate-fade-in"
                style={{ animationDelay: `${idx * 50}ms` }}
              >
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs text-slate-500">
                    Event #{event.id} - {new Date(event.received_at).toLocaleString()}
                  </span>
                  {event.client_timestamp && (
                    <span className="text-xs text-slate-600">
                      Client: {new Date(event.client_timestamp).toLocaleString()}
                    </span>
                  )}
                </div>
                
                {event.normalized_stack && (
                  <div className="bg-slate-900 rounded p-3 overflow-x-auto">
                    <pre className="text-xs text-slate-400 font-mono whitespace-pre-wrap">
                      {event.normalized_stack}
                    </pre>
                  </div>
                )}

                {event.payload_json?.url && (
                  <div className="mt-3 text-xs text-slate-500">
                    <span className="text-slate-600">URL:</span> {event.payload_json.url}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function StatusFilter({ value, onChange }) {
  const statuses = [
    { value: '', label: 'All' },
    { value: 'open', label: 'Open' },
    { value: 'resolved', label: 'Resolved' },
    { value: 'ignored', label: 'Ignored' },
  ];

  return (
    <div className="flex gap-1 p-1 bg-slate-800/50 rounded-lg">
      {statuses.map((status) => (
        <button
          key={status.value}
          onClick={() => onChange(status.value)}
          className={`
            px-3 py-1.5 text-xs font-medium rounded-md transition-all
            ${value === status.value
              ? 'bg-slate-700 text-slate-200'
              : 'text-slate-500 hover:text-slate-300'
            }
          `}
        >
          {status.label}
        </button>
      ))}
    </div>
  );
}

function AutoRefreshToggle({ enabled, interval, onToggle, onIntervalChange }) {
  const intervals = [5, 10, 30, 60];

  return (
    <div className="flex items-center gap-2">
      <button
        onClick={onToggle}
        className={`
          flex items-center gap-2 px-3 py-1.5 text-xs font-medium rounded-lg transition-all
          ${enabled
            ? 'bg-green-500/20 text-green-400 border border-green-500/30'
            : 'bg-slate-800/50 text-slate-500 hover:text-slate-300'
          }
        `}
      >
        <div className={`w-2 h-2 rounded-full ${enabled ? 'bg-green-400 animate-pulse' : 'bg-slate-600'}`} />
        Auto
      </button>
      
      {enabled && (
        <select
          value={interval}
          onChange={(e) => onIntervalChange(Number(e.target.value))}
          className="bg-slate-800 text-slate-300 text-xs rounded px-2 py-1 border border-slate-700 focus:outline-none focus:border-slate-600"
        >
          {intervals.map((sec) => (
            <option key={sec} value={sec}>{sec}s</option>
          ))}
        </select>
      )}
    </div>
  );
}

export default function App() {
  const [issues, setIssues] = useState([]);
  const [selectedIssue, setSelectedIssue] = useState(null);
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [eventsLoading, setEventsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [statusFilter, setStatusFilter] = useState('');
  const [health, setHealth] = useState(null);
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [refreshInterval, setRefreshInterval] = useState(10);
  const [lastRefresh, setLastRefresh] = useState(null);

  // Fetch issues
  const loadIssues = (showLoading = true) => {
    if (showLoading) setLoading(true);
    fetchIssues({ status: statusFilter || null })
      .then((data) => {
        setIssues(data.items);
        setError(null);
        setLastRefresh(new Date());
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadIssues(true);
  }, [statusFilter]);

  // Fetch health
  useEffect(() => {
    fetchHealth().then(setHealth).catch(() => {});
  }, []);

  // Fetch events when issue selected
  useEffect(() => {
    if (!selectedIssue) {
      setEvents([]);
      return;
    }

    setEventsLoading(true);
    fetchIssueEvents(selectedIssue.id)
      .then((data) => setEvents(data.items))
      .catch(() => setEvents([]))
      .finally(() => setEventsLoading(false));
  }, [selectedIssue?.id]);

  // Auto-refresh (off by default)
  useEffect(() => {
    if (!autoRefresh) return;

    const interval = setInterval(() => {
      loadIssues(false);
    }, refreshInterval * 1000);

    return () => clearInterval(interval);
  }, [autoRefresh, refreshInterval, statusFilter]);

  return (
    <div className="min-h-screen bg-[#0a0a0f] text-slate-300">
      {/* Header */}
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur-sm sticky top-0 z-10">
        <div className="flex items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 bg-gradient-to-br from-red-500 to-orange-600 rounded-lg flex items-center justify-center">
              <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
            </div>
            <div>
              <h1 className="text-lg font-semibold text-slate-100">Errflow</h1>
              <p className="text-xs text-slate-600">Error Viewer</p>
            </div>
          </div>
          
          <div className="flex items-center gap-4">
            <StatusFilter value={statusFilter} onChange={setStatusFilter} />
            
            <div className="w-px h-6 bg-slate-700" />
            
            <AutoRefreshToggle
              enabled={autoRefresh}
              interval={refreshInterval}
              onToggle={() => setAutoRefresh(!autoRefresh)}
              onIntervalChange={setRefreshInterval}
            />
            
            <button
              onClick={() => loadIssues(true)}
              className="p-1.5 text-slate-500 hover:text-slate-300 hover:bg-slate-800 rounded transition-all"
              title="Refresh now"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
            </button>
            
            {lastRefresh && (
              <span className="text-xs text-slate-600">
                Updated {formatDate(lastRefresh.toISOString())}
              </span>
            )}
            
            {health && (
              <div className="flex items-center gap-2 text-xs text-slate-600">
                <div className={`w-2 h-2 rounded-full ${health.status === 'ok' ? 'bg-green-500' : 'bg-red-500'}`} />
                <span>v{health.version}</span>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Main content */}
      <div className="flex h-[calc(100vh-73px)]">
        {/* Issues list */}
        <div className="w-96 border-r border-slate-800 overflow-auto bg-slate-900/30">
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <div className="w-8 h-8 border-2 border-red-500 border-t-transparent rounded-full animate-spin" />
            </div>
          ) : error ? (
            <div className="p-6 text-center">
              <div className="text-red-400 text-sm mb-2">Failed to load issues</div>
              <p className="text-slate-600 text-xs">{error}</p>
            </div>
          ) : issues.length === 0 ? (
            <div className="p-6 text-center text-slate-600">
              <svg className="w-12 h-12 mx-auto mb-3 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <p className="text-sm">No issues found</p>
              <p className="text-xs mt-1">Errors will appear here</p>
            </div>
          ) : (
            <div>
              <div className="px-4 py-3 text-xs text-slate-600 border-b border-slate-800">
                {issues.length} issue{issues.length !== 1 ? 's' : ''}
              </div>
              {issues.map((issue) => (
                <IssueCard
                  key={issue.id}
                  issue={issue}
                  onClick={setSelectedIssue}
                  isSelected={selectedIssue?.id === issue.id}
                />
              ))}
            </div>
          )}
        </div>

        {/* Issue detail */}
        <IssueDetail
          issue={selectedIssue}
          events={events}
          loading={eventsLoading}
        />
      </div>
    </div>
  );
}

