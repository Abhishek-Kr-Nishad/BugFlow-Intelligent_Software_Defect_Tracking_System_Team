
# BugFlow API Test Cases

## Test Case 1: Home API
- Test ID: API_001
- Endpoint: GET /
- Purpose: Verify that the home API is working.
- Expected Status Code: 200
- Expected Response: {"message": "Welcome to BugFlow API"}

## Test Case 2: Health Check API
- Test ID: API_002
- Endpoint: GET /health
- Purpose: Verify that the API health check is working.
- Expected Status Code: 200
- Expected Response: {"status": "healthy", "message": "BugFlow API is running smoothly."}
## Test Case 3: User Registration
- Test ID: API_003
- Endpoint: POST /api/v1/auth/register
- Purpose: Verify that a new user can register successfully.
- Expected Status Code: 201
- Expected Result: The response contains the registered user's details and does not expose the password hash.

## Test Case 4: Duplicate Email Registration
- Test ID: API_004
- Endpoint: POST /api/v1/auth/register
- Purpose: Verify that registration rejects an email address that is already registered.
- Expected Status Code: 409

## Test Case 5: Login with Invalid Password
- Test ID: API_005
- Endpoint: POST /api/v1/auth/login
- Purpose: Verify that login rejects an incorrect password.
- Expected Status Code: 401

## Test Case 6: Login with Valid Credentials
- Test ID: API_006
- Endpoint: POST /api/v1/auth/login
- Purpose: Verify that valid credentials return an access token.
- Expected Status Code: 200
- Expected Result: The response contains an access token and token type `bearer`.

## Test Case 7: Access Current User Without Authentication
- Test ID: API_007
- Endpoint: GET /api/v1/auth/me
- Purpose: Verify that the current-user endpoint rejects requests without a valid access token.
- Expected Status Code: 401

## Test Case 8: Access Current User with Valid Token
- Test ID: API_008
- Endpoint: GET /api/v1/auth/me
- Purpose: Verify that a valid access token allows access to the current user's details.
- Expected Status Code: 200