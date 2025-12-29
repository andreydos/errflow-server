"""Seed database with demo project."""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.auth import hash_secret
from app.db import get_db_context
from app.models import Project
from sqlalchemy import select


DEMO_PROJECT = {
    "project_key": "demo-web",
    "project_secret": "demo-secret",
    "name": "Demo Web",
}


async def seed_demo_project() -> None:
    """Create or update the demo project."""
    async with get_db_context() as db:
        # Check if project already exists
        result = await db.execute(
            select(Project).where(Project.project_key == DEMO_PROJECT["project_key"])
        )
        existing = result.scalar_one_or_none()

        if existing:
            print(f"Demo project already exists: {existing.project_key}")
            print("  Updating secret hash...")
            existing.project_secret_hash = hash_secret(DEMO_PROJECT["project_secret"])
        else:
            print("Creating demo project...")
            project = Project(
                project_key=DEMO_PROJECT["project_key"],
                project_secret_hash=hash_secret(DEMO_PROJECT["project_secret"]),
                name=DEMO_PROJECT["name"],
            )
            db.add(project)

        await db.commit()

    print()
    print("Demo project credentials:")
    print(f"  Project Key:    {DEMO_PROJECT['project_key']}")
    print(f"  Project Secret: {DEMO_PROJECT['project_secret']}")
    print()
    print("Use these headers in API requests:")
    print(f"  X-Project-Key: {DEMO_PROJECT['project_key']}")
    print(f"  Authorization: Bearer {DEMO_PROJECT['project_secret']}")
    print()
    print("Example curl command:")
    print('''
curl -X POST http://localhost:8000/api/v1/events \\
  -H "Content-Type: application/json" \\
  -H "X-Project-Key: demo-web" \\
  -H "Authorization: Bearer demo-secret" \\
  -d '{
    "exception": {
      "name": "TypeError",
      "message": "Cannot read properties of undefined",
      "stack": "TypeError: Cannot read properties of undefined\\n    at App.render (app.js:42:15)\\n    at dispatch (react-dom.js:100:1)"
    },
    "level": "error",
    "url": "https://example.com/dashboard",
    "environment": "production"
  }'
''')


def main() -> None:
    """Entry point for seed script."""
    print("==> Seeding errflow database")
    print()
    asyncio.run(seed_demo_project())
    print("==> Done!")


if __name__ == "__main__":
    main()


