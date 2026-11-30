
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. USERS
CREATE TABLE users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(30) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. PROJECTS
CREATE TABLE projects (
    project_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_name VARCHAR(150) NOT NULL,
    description TEXT,
    created_by UUID NOT NULL REFERENCES users(user_id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. PROJECT MEMBERS
CREATE TABLE project_members (
    project_id UUID REFERENCES projects(project_id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(user_id) ON DELETE CASCADE,
    role VARCHAR(30) NOT NULL,
    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (project_id, user_id)
);

-- 4. SPRINTS
CREATE TABLE sprints (
    sprint_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
    sprint_name VARCHAR(100) NOT NULL,
    goal TEXT,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status VARCHAR(20) DEFAULT 'planned',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. RELEASES
CREATE TABLE releases (
    release_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
    version_number VARCHAR(50) NOT NULL,
    release_name VARCHAR(100),
    description TEXT,
    release_date DATE,
    status VARCHAR(20) DEFAULT 'planned',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 6. ISSUES
CREATE TABLE issues (
    issue_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(project_id),
    sprint_id UUID REFERENCES sprints(sprint_id) ON DELETE SET NULL,
    release_id UUID REFERENCES releases(release_id) ON DELETE SET NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    issue_type VARCHAR(50),
    severity VARCHAR(20),
    priority VARCHAR(20),
    status VARCHAR(30),
    created_by UUID NOT NULL REFERENCES users(user_id),
    assigned_to UUID REFERENCES users(user_id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CHECK (issue_type IN (
        'bug', 'feature_request', 'enhancement', 'technical_debt'
    ) OR issue_type IS NULL),

    CHECK (severity IN (
        'critical', 'high', 'medium', 'low'
    ) OR severity IS NULL),

    CHECK (priority IN (
        'urgent', 'high', 'medium', 'low'
    ) OR priority IS NULL),

    CHECK (status IN (
        'open', 'in_progress', 'resolved', 'closed'
    ) OR status IS NULL)
);

-- 7. COMMENTS
CREATE TABLE comments (
    comment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    issue_id UUID NOT NULL REFERENCES issues(issue_id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    comment_text TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 8. ISSUE HISTORY
CREATE TABLE issue_history (
    history_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    issue_id UUID NOT NULL REFERENCES issues(issue_id) ON DELETE CASCADE,
    changed_by UUID NOT NULL REFERENCES users(user_id),
    field_changed VARCHAR(255) NOT NULL,
    old_value TEXT,
    new_value TEXT,
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 9. ISSUE RESOLUTION
CREATE TABLE issue_resolution (
    resolution_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    issue_id UUID NOT NULL UNIQUE REFERENCES issues(issue_id) ON DELETE CASCADE,
    resolved_by UUID NOT NULL REFERENCES users(user_id),
    root_cause TEXT NOT NULL,
    debugging_steps TEXT,
    solution_description TEXT NOT NULL,
    is_verified BOOLEAN DEFAULT FALSE,
    resolved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 10. ISSUE ATTACHMENTS
CREATE TABLE issue_attachments (
    attachment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    issue_id UUID NOT NULL REFERENCES issues(issue_id) ON DELETE CASCADE,
    uploaded_by UUID NOT NULL REFERENCES users(user_id),
    file_name VARCHAR(255) NOT NULL,
    file_path TEXT NOT NULL,
    file_type VARCHAR(100),
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 11. NOTIFICATIONS
CREATE TABLE notifications (
    notification_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    issue_id UUID REFERENCES issues(issue_id) ON DELETE CASCADE,
    message TEXT NOT NULL,
    notification_type VARCHAR(50) NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 12. AI RECOMMENDATIONS
CREATE TABLE ai_recommendations (
    recommendation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    issue_id UUID NOT NULL REFERENCES issues(issue_id) ON DELETE CASCADE,
    predicted_severity VARCHAR(20),
    suggested_priority VARCHAR(20),
    possible_root_cause TEXT,
    suggested_solution TEXT,
    confidence_score NUMERIC(5,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
