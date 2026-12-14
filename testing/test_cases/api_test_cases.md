
# BugFlow API Test Cases

## 1. Authentication and User Management

### Test Case 1: Home API
- Test ID: API_001
- Endpoint: GET /
- Purpose: Verify that the home API is working.
- Expected Status Code: 200
- Status: Tested

### Test Case 2: Health Check API
- Test ID: API_002
- Endpoint: GET /health
- Purpose: Verify API health.
- Expected Status Code: 200
- Status: Tested

### Test Case 3: User Registration
- Test ID: API_003
- Endpoint: POST /api/v1/auth/register
- Purpose: Verify successful user registration.
- Expected Status Code: 201
- Status: Tested

### Test Case 4: Duplicate Email Registration
- Test ID: API_004
- Endpoint: POST /api/v1/auth/register
- Purpose: Reject duplicate email addresses.
- Expected Status Code: 409
- Status: Tested

### Test Case 5: Login with Invalid Password
- Test ID: API_005
- Endpoint: POST /api/v1/auth/login
- Purpose: Reject incorrect credentials.
- Expected Status Code: 401
- Status: Tested

### Test Case 6: Login with Valid Credentials
- Test ID: API_006
- Endpoint: POST /api/v1/auth/login
- Purpose: Verify access-token generation.
- Expected Status Code: 200
- Status: Tested

### Test Case 7: Access Without Authentication
- Test ID: API_007
- Endpoint: GET /api/v1/auth/me
- Purpose: Reject unauthenticated requests.
- Expected Status Code: 401
- Status: Tested

### Test Case 8: Access with Valid Token
- Test ID: API_008
- Endpoint: GET /api/v1/auth/me
- Purpose: Retrieve authenticated user details.
- Expected Status Code: 200
- Status: Tested

## 2. Sprint Management

### Test Case 9: Create Sprint
- Test ID: API_009
- Endpoint: POST /api/v1/projects/{project_id}/sprints
- Purpose: Create a sprint with valid details.
- Expected Status Code: 201
- Status: Tested

### Test Case 10: List Project Sprints
- Test ID: API_010
- Endpoint: GET /api/v1/projects/{project_id}/sprints
- Purpose: Retrieve project sprints.
- Expected Status Code: 200
- Status: Tested

### Test Case 11: Retrieve Sprint
- Test ID: API_011
- Endpoint: GET /api/v1/projects/{project_id}/sprints/{sprint_id}
- Purpose: Retrieve a sprint by ID.
- Expected Status Code: 200
- Status: Tested

### Test Case 12: Update Sprint
- Test ID: API_012
- Endpoint: PATCH /api/v1/projects/{project_id}/sprints/{sprint_id}
- Purpose: Update sprint information.
- Expected Status Code: 200
- Status: Tested

### Test Case 13: Delete Sprint
- Test ID: API_013
- Endpoint: DELETE /api/v1/projects/{project_id}/sprints/{sprint_id}
- Purpose: Delete an existing sprint.
- Expected Status Code: 200
- Status: Tested

### Test Case 14: Invalid Sprint Dates
- Test ID: API_014
- Endpoint: POST /api/v1/projects/{project_id}/sprints
- Purpose: Reject a sprint whose end date precedes its start date.
- Expected Status Code: 422
- Status: Tested

### Test Case 15: Sprint Role-Based Access
- Test ID: API_015
- Endpoint: Sprint creation endpoint
- Purpose: Prevent ordinary developers from creating sprints.
- Expected Status Code: 403
- Status: Tested

## 3. Issue Resolution Management

### Test Case 16: Create Issue Resolution
- Test ID: API_016
- Endpoint: POST /api/v1/issues/{issue_id}/resolution
- Purpose: Record the root cause and solution of an issue.
- Expected Status Code: 201
- Status: Tested

### Test Case 17: Retrieve Issue Resolution
- Test ID: API_017
- Endpoint: GET /api/v1/issues/{issue_id}/resolution
- Purpose: Retrieve the resolution details.
- Expected Status Code: 200
- Status: Tested

### Test Case 18: Prevent Duplicate Resolution
- Test ID: API_018
- Endpoint: POST /api/v1/issues/{issue_id}/resolution
- Purpose: Prevent multiple resolutions for the same issue.
- Expected Status Code: 409
- Status: Tested

### Test Case 19: Resolution Verification RBAC
- Test ID: API_019
- Endpoint: PATCH /api/v1/issues/{issue_id}/resolution
- Purpose: Restrict resolution verification to project managers or admins.
- Expected Status Code: 403 for unauthorized developer; 200 for authorized manager.
- Status: Tested

## 4. Analytics and Reporting

### Test Case 20: Retrieve Project Analytics
- Test ID: API_020
- Endpoint: GET /api/v1/projects/{project_id}/analytics
- Purpose: Retrieve issue counts, severity, priority, resolution rate, trends, sprint and release breakdowns.
- Expected Status Code: 200
- Status: Tested

### Test Case 21: Export Project Analytics CSV
- Test ID: API_021
- Endpoint: GET /api/v1/projects/{project_id}/analytics/export.csv
- Purpose: Export project issue information as a downloadable CSV report.
- Expected Status Code: 200
- Expected Content Type: text/csv
- Status: Tested

## 5. Test Execution Summary

- Test suite: Pytest
- Test environment: Python virtual environment and in-memory SQLite
- Total automated tests executed: 20
- Passed: 20
- Failed: 0
- Warnings: 1 non-blocking Starlette/httpx deprecation warning
- Overall result: PASS
