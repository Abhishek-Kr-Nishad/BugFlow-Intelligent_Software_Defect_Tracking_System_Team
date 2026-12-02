# BugFlow Database Documentation

## Overview
BugFlow is an Intelligent Software Defect Tracking System with Resolution Assistance.
The database uses PostgreSQL, SQLAlchemy ORM, and Alembic.

## Technology Stack
- PostgreSQL
- Python and FastAPI
- SQLAlchemy ORM
- Alembic migrations

## Database Tables
1. users - User accounts and roles
2. projects - Project information
3. project_members - Project membership
4. sprints - Sprint schedules and goals
5. releases - Release and version information
6. issues - Bugs, feature requests, enhancements and technical debt
7. comments - Issue comments
8. issue_history - Tracks issue changes
9. issue_resolution - Root causes and solutions
10. issue_attachments - Attachment metadata
11. notifications - User notifications
12. ai_recommendations - AI-generated recommendations

## Database Relationships
- Projects contain members, sprints, releases and issues.
- Issues can have comments, history, attachments and AI recommendations.
- Issues can belong to a sprint and a release.
- An issue can have one resolution record.

Refer to `er.png` for the Entity Relationship Diagram.

## Database Setup
1. Install PostgreSQL.
2. Create the database configured in `.env`.
3. Install dependencies using `pip install -r backend/requirements.txt`.

## SQL Files
- `schema.sql` defines the 12 database tables.
- `seed.sql` contains sample data.
- `er.png` shows the database relationships.

For a fresh database, execute the SQL files in order:
- `psql -U postgres -d bugflow_db -f schema.sql`
- `psql -U postgres -d bugflow_db -f seed.sql`

Replace `bugflow_db` if your configured database has a different name.

## Alembic Migrations
Migration files are located in `backend/alembic/versions/`.

View migration history:
`python -m alembic history`

View current revision:
`python -m alembic current`

Do not apply migrations to an existing database without checking its schema and revision first.

## Important Notes
- Keep credentials in `.env`.
- Never commit `.env`.
- Keep SQL scripts and SQLAlchemy models synchronized.
- Use sample seed data for development and demonstration.
