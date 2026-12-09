# Database

| Table | Purpose |
|---|---|
| jobs | Stable source keys, listing metadata, active status, deadlines and nullable 384-dimensional vectors |
| workspaces | User-owned profile and workflow records with optimistic revision checking |
| alert_preferences | Opt-in cadence, account email and UTC digest cursor |
| audit_events | Workspace and alert actions without stored content |

Alembic installs pgvector and creates the tables. The preview uses SQLite and sample listings. Workspace writes require the most recently read revision. The provider refresh updates each board transactionally and preserves its original ingestion timestamp.

To back up production, use PostgreSQL backups and verify restoration periodically. Backups, retention policies, and data-region settings are deployment responsibilities.
