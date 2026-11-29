
# BugFlow Database

## Project Overview
BugFlow is an Intelligent Software Defect Tracking System with Resolution Assistance.

This database stores users, projects, project members, issues, comments, and issue history.

## Technologies Used
- PostgreSQL
- SQL
- pgAdmin 4

## Database Tables

| Table | Purpose |
|---|---|
| users | Stores user account details and roles |
| projects | Stores project information |
| project_members | Connects users with projects |
| issues | Stores bugs, feature requests, and other issues |
| comments | Stores comments on issues |
| issue_history | Tracks changes made to issues |

## Database Relationships
- One user can create multiple projects.
- Users can join multiple projects.
- One project can contain multiple issues.
- Users can report and be assigned issues.
- One issue can have multiple comments.
- One issue can have multiple history records.

## Files Included
- `schema.sql` - Creates all six database tables and constraints.
- `seed.sql` - Inserts sample database records.
- `er_diagram.png` - Shows the database relationships.

## Setup Instructions

### Step 1: Create a PostgreSQL database
Create a new database named `bugflow`.

### Step 2: Create tables
Open pgAdmin Query Tool and execute `schema.sql`.

### Step 3: Insert sample data
Execute `seed.sql` in the same database.

## Testing
The schema and seed scripts were tested successfully using a separate PostgreSQL test database.

All six tables were created and sample records were inserted successfully.
