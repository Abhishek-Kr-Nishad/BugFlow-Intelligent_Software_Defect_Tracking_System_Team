
# BugFlow Functional Test Cases

## Test Case 1: Verify Application Home Page

- Test ID: FUNC_001
- Feature: Home Page
- Objective: Verify that the application home endpoint responds correctly.
- Preconditions: BugFlow backend server is running.
- Steps:
  1. Send a GET request to the home endpoint (/).
  2. Check the response received.
- Expected Result: The application returns a welcome message.
- Status: Not Tested

## Test Case 2: Verify API Health Status

- Test ID: FUNC_002
- Feature: Health Check
- Objective: Verify that the API health endpoint reports its status.
- Preconditions: BugFlow backend server is running.
- Steps:
  1. Send a GET request to the health endpoint (/health).
  2. Check the returned status.
- Expected Result: The API returns a healthy status.
- Status: Not Tested

## Test Case 3: Verify Invalid Endpoint

- Test ID: FUNC_003
- Feature: Error Handling
- Objective: Verify that an invalid endpoint is handled correctly.
- Preconditions: BugFlow backend server is running.
- Steps:
  1. Send a GET request to an invalid endpoint (/invalid).
  2. Check the response status code.
- Expected Result: The API returns HTTP 404 Not Found.
- Status: Not Tested
## Test Case 4: User Registration and Login

- Test ID: FUNC_004
- Feature: Authentication
- Objective: Verify that a user can register and log in.
- Preconditions: Backend server is running.
- Steps:
  1. Register a user using POST /api/v1/auth/register.
  2. Log in using POST /api/v1/auth/login with the same credentials.
  3. Check the response.
- Expected Result: Registration succeeds, and login returns an access token.
- Status: Not Tested

## Test Case 5: Access Current User

- Test ID: FUNC_005
- Feature: Authentication
- Objective: Verify that the current-user endpoint requires a valid access token.
- Preconditions: A user account has been registered and logged in.
- Steps:
  1. Send GET /api/v1/auth/me without an access token.
  2. Send the same request with the valid access token.
- Expected Result: The unauthenticated request returns 401. The authenticated request returns 200 and the user's details.
- Status: Not Tested

## Test Case 6: Role-Based Access Control

- Test ID: FUNC_006
- Feature: Role Permissions
- Objective: Verify that users can perform only actions permitted for their roles.
- Preconditions: A project exists and users with different roles are available.
- Steps:
  1. Log in as a tester and attempt to assign an issue.
  2. Log in as a project manager or admin and attempt the same action.
- Expected Result: The tester's request is denied with 403. The authorized user's request succeeds.
- Status: Not Tested

## Test Case 7: Issue Creation and Status Transition

- Test ID: FUNC_007
- Feature: Issue Lifecycle
- Objective: Verify that an issue can be created and its status updated.
- Preconditions: A project exists and the user has permission to create and update issues.
- Steps:
  1. Create an issue using POST /api/v1/projects/{project_id}/issues.
  2. Record the returned issue ID.
  3. Update the issue status using PATCH /api/v1/issues/{issue_id}.
  4. Retrieve the issue and verify its status.
- Expected Result: The issue is created successfully and its status changes to the requested value.
- Status: Not Tested

## Test Case 8: Issue Comments

- Test ID: FUNC_008
- Feature: Collaboration
- Objective: Verify that project members can add and view issue comments.
- Preconditions: An issue exists and the user is a member of its project.
- Steps:
  1. Add a comment using POST /api/v1/issues/{issue_id}/comments.
  2. Retrieve comments using GET /api/v1/issues/{issue_id}/comments.
  3. Check that the new comment appears in the response.
- Expected Result: The comment is created and appears in the issue's comment list.
- Status: Not Tested
## Test Case 9: Create Issue
- Test ID: API_009
- Endpoint: POST /api/v1/projects/{project_id}/issues
- Purpose: Verify that an authorized project member can create an issue.
- Expected Status Code: 201
- Expected Result: The response contains the newly created issue details and issue ID.
- Status: Not Tested

## Test Case 10: Restrict Issue Assignment by Role
- Test ID: API_010
- Endpoint: PATCH /api/v1/issues/{issue_id}
- Purpose: Verify that a developer cannot assign an issue when the action requires a project manager or admin.
- Expected Status Code: 403
- Expected Result: The request is denied.
- Status: Not Tested

## Test Case 11: Update Issue Status
- Test ID: API_011
- Endpoint: PATCH /api/v1/issues/{issue_id}
- Purpose: Verify that an authorized user can update an issue's status.
- Expected Status Code: 200
- Expected Result: The response shows the updated status.
- Status: Not Tested

## Test Case 12: Add and Retrieve Issue Comments
- Test ID: API_012
- Endpoint: POST /api/v1/issues/{issue_id}/comments
- Purpose: Verify that a project member can add a comment to an issue.
- Expected Status Code: 201
- Expected Result: The response contains the created comment.
- Status: Not Tested

## Test Case 13: Restrict Comments for Non-Members
- Test ID: API_013
- Endpoint: GET /api/v1/issues/{issue_id}/comments
- Purpose: Verify that a user who is not a project member cannot view issue comments.
- Expected Status Code: 403
- Expected Result: Access is denied.
- Status: Not Tested
