# Errflow Viewer

Simple frontend for viewing errors stored by errflow-server.

## Setup

```bash
cd frontend
npm install
npm run dev
```

Opens at http://localhost:5175

## Requirements

- Node.js 18+
- errflow-server running on http://localhost:8000
- Demo project seeded (`python -m scripts.seed`)

## Features

- View all issues
- Filter by status (open/resolved/ignored)
- View issue details and stack traces
- Auto-refresh every 10 seconds
- Dark theme with Tailwind CSS

