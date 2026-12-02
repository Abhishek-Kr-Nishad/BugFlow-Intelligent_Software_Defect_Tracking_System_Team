
-- ==========================================
-- BUGFLOW SAMPLE DATABASE DATA
-- Sample records for all 12 database tables
-- ==========================================

-- 1. USERS
INSERT INTO users (
    user_id, name, email, password_hash, role
)
VALUES
(
    '11111111-1111-4111-8111-111111111111',
    'Admin User',
    'admin@example.com',
    'sample_hash_1',
    'admin'
),
(
    '22222222-2222-4222-8222-222222222222',
    'Developer User',
    'developer@example.com',
    'sample_hash_2',
    'developer'
)
ON CONFLICT DO NOTHING;


-- 2. PROJECTS
INSERT INTO projects (
    project_id, project_name, description, created_by
)
VALUES (
    '33333333-3333-4333-8333-333333333333',
    'BugFlow Demo',
    'Sample issue tracking project',
    '11111111-1111-4111-8111-111111111111'
)
ON CONFLICT DO NOTHING;


-- 3. PROJECT MEMBERS
INSERT INTO project_members (
    project_id, user_id, role
)
VALUES
(
    '33333333-3333-4333-8333-333333333333',
    '11111111-1111-4111-8111-111111111111',
    'project_manager'
),
(
    '33333333-3333-4333-8333-333333333333',
    '22222222-2222-4222-8222-222222222222',
    'developer'
)
ON CONFLICT DO NOTHING;


-- 4. SPRINTS
INSERT INTO sprints (
    sprint_id, project_id, sprint_name, goal,
    start_date, end_date, status
)
VALUES (
    '77777777-7777-4777-8777-777777777777',
    '33333333-3333-4333-8333-333333333333',
    'Sprint 1',
    'Complete issue tracking and bug fixing',
    '2026-11-30',
    '2026-12-07',
    'active'
)
ON CONFLICT DO NOTHING;


-- 5. RELEASES
INSERT INTO releases (
    release_id, project_id, version_number,
    release_name, description, release_date, status
)
VALUES (
    '88888888-8888-4888-8888-888888888888',
    '33333333-3333-4333-8333-333333333333',
    '1.0.0',
    'BugFlow Initial Release',
    'Initial release of the BugFlow issue tracking system',
    '2026-12-10',
    'planned'
)
ON CONFLICT DO NOTHING;


-- 6. ISSUES
INSERT INTO issues (
    issue_id, project_id, sprint_id, release_id,
    title, description, issue_type, severity,
    priority, status, created_by, assigned_to
)
VALUES
(
    '44444444-4444-4444-8444-444444444444',
    '33333333-3333-4333-8333-333333333333',
    '77777777-7777-4777-8777-777777777777',
    '88888888-8888-4888-8888-888888888888',
    'Login button not working',
    'The login button does not respond when clicked.',
    'bug',
    'high',
    'high',
    'open',
    '11111111-1111-4111-8111-111111111111',
    '22222222-2222-4222-8222-222222222222'
),
(
    '99999999-9999-4999-8999-999999999999',
    '33333333-3333-4333-8333-333333333333',
    '77777777-7777-4777-8777-777777777777',
    '88888888-8888-4888-8888-888888888888',
    'Dashboard loading issue',
    'Dashboard takes too long to load after login.',
    'bug',
    'medium',
    'medium',
    'resolved',
    '11111111-1111-4111-8111-111111111111',
    '22222222-2222-4222-8222-222222222222'
)
ON CONFLICT DO NOTHING;


-- 7. COMMENTS
INSERT INTO comments (
    comment_id, issue_id, user_id, comment_text
)
VALUES
(
    '55555555-5555-4555-8555-555555555555',
    '44444444-4444-4444-8444-444444444444',
    '22222222-2222-4222-8222-222222222222',
    'I will investigate this issue.'
),
(
    'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    '99999999-9999-4999-8999-999999999999',
    '22222222-2222-4222-8222-222222222222',
    'Performance optimization completed successfully.'
)
ON CONFLICT DO NOTHING;


-- 8. ISSUE HISTORY
INSERT INTO issue_history (
    history_id, issue_id, changed_by,
    field_changed, old_value, new_value
)
VALUES
(
    '66666666-6666-4666-8666-666666666666',
    '44444444-4444-4444-8444-444444444444',
    '22222222-2222-4222-8222-222222222222',
    'status',
    NULL,
    'open'
),
(
    'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb',
    '99999999-9999-4999-8999-999999999999',
    '22222222-2222-4222-8222-222222222222',
    'status',
    'in_progress',
    'resolved'
)
ON CONFLICT DO NOTHING;


-- 9. ISSUE RESOLUTION
INSERT INTO issue_resolution (
    resolution_id, issue_id, resolved_by,
    root_cause, debugging_steps,
    solution_description, is_verified
)
VALUES (
    'cccccccc-cccc-4ccc-8ccc-cccccccccccc',
    '99999999-9999-4999-8999-999999999999',
    '22222222-2222-4222-8222-222222222222',
    'Unoptimized database queries caused slow dashboard loading.',
    'Reviewed database queries and identified unnecessary repeated queries.',
    'Optimized database queries and improved dashboard response time.',
    TRUE
)
ON CONFLICT DO NOTHING;


-- 10. ISSUE ATTACHMENTS
INSERT INTO issue_attachments (
    attachment_id, issue_id, uploaded_by,
    file_name, file_path, file_type
)
VALUES (
    'dddddddd-dddd-4ddd-8ddd-dddddddddddd',
    '44444444-4444-4444-8444-444444444444',
    '22222222-2222-4222-8222-222222222222',
    'login_error_screenshot.png',
    'uploads/login_error_screenshot.png',
    'image/png'
)
ON CONFLICT DO NOTHING;


-- 11. NOTIFICATIONS
INSERT INTO notifications (
    notification_id, user_id, issue_id,
    message, notification_type, is_read
)
VALUES (
    'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee',
    '22222222-2222-4222-8222-222222222222',
    '44444444-4444-4444-8444-444444444444',
    'You have been assigned a new high-priority issue.',
    'issue_assigned',
    FALSE
)
ON CONFLICT DO NOTHING;


-- 12. AI RECOMMENDATIONS
INSERT INTO ai_recommendations (
    recommendation_id, issue_id,
    predicted_severity, suggested_priority,
    possible_root_cause, suggested_solution,
    confidence_score
)
VALUES (
    'ffffffff-ffff-4fff-8fff-ffffffffffff',
    '44444444-4444-4444-8444-444444444444',
    'high',
    'high',
    'Possible JavaScript event handling issue.',
    'Check the login button event listener and browser console errors.',
    92.50
)
ON CONFLICT DO NOTHING;


-- ==========================================
-- END OF BUGFLOW SAMPLE DATA
-- ==========================================
