# BugFlow Database

## Project Overview

BugFlow is an Intelligent Software Defect Tracking System with Resolution Assistance.

The database is designed to manage users, projects, project members, issues, comments, issue history, resolutions, attachments, notifications, AI recommendations, sprints, and releases.

## Technologies Used

- PostgreSQL
- SQL
- pgAdmin 4
- SQLAlchemy

## Database Tables

| Table | Purpose |
|---|---|
| users | Stores user account details and roles |
| projects | Stores project information |
| project_members | Connects users with projects |
| issues | Stores bugs, feature requests, enhancements, and technical debt |
| comments | Stores comments on issues |
| issue_history | Tracks changes made to issues |
| issue_resolution | Stores root causes, debugging steps, and solutions |
| issue_attachments | Stores issue attachment metadata |
| notifications | Stores user notifications |
| ai_recommendations | Stores AI-based issue recommendations |
| sprints | Manages project sprints |
| releases | Stores project release information |

## Database Relationships

- One user can create multiple projects.
- Users can join multiple projects.
- One project can contain multiple issues.
- Users can report and be assigned issues.
- One issue can have multiple comments.
- One issue can have multiple history records.
- One issue can have a resolution record.
- One issue can have multiple attachments.
- Users can receive multiple notifications.
- One issue can have multiple AI recommendation records.
- One project can contain multiple sprints and releases.
- Issues can be associated with sprints and releases.

## Files Included

- `schema.sql` - Creates all 12 database tables, relationships, and constraints.
- `seed.sql` - Inserts sample records into the database tables.
- `er.png` - Shows the database entity relationships.
- `models.py` - Defines SQLAlchemy database models.

## Setup Instructions

### Step 1: Create a PostgreSQL database

Create a new database named `bugflow`.

### Step 2: Create tables

Open pgAdmin 4 Query Tool, connect to the `bugflow` database, and execute `schema.sql`.

### Step 3: Insert sample data

Execute `seed.sql` in the same database after creating the tables.

### Step 4: Verify the tables

Execute the following query:

```sql
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;
```

## Testing

The database schema and sample data scripts are intended to be tested using a separate PostgreSQL test database.

Verify that all 12 tables are created successfully and that the sample records are inserted with the correct relationships.