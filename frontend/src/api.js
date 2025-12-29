// API client for errflow-server
// Using demo credentials - in production would use env vars

const API_BASE = '/api/v1';
const PROJECT_KEY = 'demo-web';
const PROJECT_SECRET = 'demo-secret';

const headers = {
  'Content-Type': 'application/json',
  'X-Project-Key': PROJECT_KEY,
  'Authorization': `Bearer ${PROJECT_SECRET}`,
};

export async function fetchIssues({ page = 1, pageSize = 20, status = null } = {}) {
  const params = new URLSearchParams({
    page: page.toString(),
    page_size: pageSize.toString(),
  });
  if (status) {
    params.set('status', status);
  }

  const response = await fetch(`${API_BASE}/issues?${params}`, { headers });
  if (!response.ok) {
    throw new Error(`Failed to fetch issues: ${response.status}`);
  }
  return response.json();
}

export async function fetchIssue(issueId) {
  const response = await fetch(`${API_BASE}/issues/${issueId}`, { headers });
  if (!response.ok) {
    throw new Error(`Failed to fetch issue: ${response.status}`);
  }
  return response.json();
}

export async function fetchIssueEvents(issueId, { page = 1, pageSize = 10 } = {}) {
  const params = new URLSearchParams({
    page: page.toString(),
    page_size: pageSize.toString(),
  });

  const response = await fetch(`${API_BASE}/issues/${issueId}/events?${params}`, { headers });
  if (!response.ok) {
    throw new Error(`Failed to fetch events: ${response.status}`);
  }
  return response.json();
}

export async function fetchHealth() {
  const response = await fetch('/health');
  return response.json();
}

