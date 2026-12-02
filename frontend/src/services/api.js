
const API_BASE_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "") + "/api/v1";

const TOKEN_KEY = "bugflow_token";
const USER_KEY = "bugflow_user";
const PROJECT_KEY = "bugflow_project_id";

// Authentication storage
export function saveAuth(token, user) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function getUser() {
  try {
    const user = localStorage.getItem(USER_KEY);
    return user ? JSON.parse(user) : null;
  } catch {
    logout();
    return null;
  }
}

export function logout() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  localStorage.removeItem(PROJECT_KEY);
}

export function getSelectedProject() {
  return localStorage.getItem(PROJECT_KEY);
}

export function setSelectedProject(projectId) {
  if (projectId) {
    localStorage.setItem(PROJECT_KEY, projectId);
  } else {
    localStorage.removeItem(PROJECT_KEY);
  }
}

// Central API request function
export async function apiRequest(endpoint, options = {}) {
  const token = getToken();

  const headers = {
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  const data = await response.json().catch(() => ({}));

  if (response.status === 401) {
    logout();

    if (window.location.pathname !== "/login") {
      window.location.href = "/login";
    }

    throw new Error("Session expired. Please login again.");
  }

  if (!response.ok) {
    const message =
      data.detail || data.message || `Request failed (${response.status})`;

    throw new Error(
      typeof message === "string" ? message : JSON.stringify(message)
    );
  }

  return data;
}

// Authentication APIs
export async function loginUser(email, password) {
  const data = await apiRequest("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });

  saveAuth(data.access_token, data.user);
  return data;
}

export async function registerUser(name, email, password, role = "tester") {
  return apiRequest("/auth/register", {
    method: "POST",
    body: JSON.stringify({ name, email, password, role }),
  });
}

export async function getCurrentUser() {
  return apiRequest("/auth/me");
}

export async function getUsers() {
  return apiRequest("/auth/users");
}

// Project APIs
export async function getProjects() {
  return apiRequest("/projects");
}

export async function createProject(projectData) {
  return apiRequest("/projects", {
    method: "POST",
    body: JSON.stringify(projectData),
  });
}

export async function getProjectMembers(projectId) {
  return apiRequest(`/projects/${projectId}/members`);
}

export async function addProjectMember(projectId, memberData) {
  return apiRequest(`/projects/${projectId}/members`, {
    method: "POST",
    body: JSON.stringify(memberData),
  });
}

// Issue APIs
export async function getProjectIssues(projectId, filters = {}) {
  const params = new URLSearchParams();

  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      params.append(key, value);
    }
  });

  const query = params.toString();
  return apiRequest(
    `/projects/${projectId}/issues${query ? `?${query}` : ""}`
  );
}

export async function createIssue(projectId, issueData) {
  return apiRequest(`/projects/${projectId}/issues`, {
    method: "POST",
    body: JSON.stringify(issueData),
  });
}

export async function getProjectIssueSummary(projectId) {
  return apiRequest(`/projects/${projectId}/issues/summary`);
}

export async function getIssue(issueId) {
  return apiRequest(`/issues/${issueId}`);
}

export async function updateIssue(issueId, updates) {
  return apiRequest(`/issues/${issueId}`, {
    method: "PATCH",
    body: JSON.stringify(updates),
  });
}

// Comments and history
export async function getIssueComments(issueId) {
  return apiRequest(`/issues/${issueId}/comments`);
}

export async function addIssueComment(issueId, commentText) {
  return apiRequest(`/issues/${issueId}/comments`, {
    method: "POST",
    body: JSON.stringify({ comment_text: commentText }),
  });
}

export async function getIssueHistory(issueId) {
  return apiRequest(`/issues/${issueId}/history`);
}

// Sprint APIs
export async function getSprints(projectId) {
  return apiRequest(`/projects/${projectId}/sprints`);
}

export async function createSprint(projectId, sprintData) {
  return apiRequest(`/projects/${projectId}/sprints`, {
    method: "POST",
    body: JSON.stringify(sprintData),
  });
}

// Resolution APIs
export async function getIssueResolution(issueId) {
  return apiRequest(`/issues/${issueId}/resolution`);
}

export async function createIssueResolution(issueId, resolutionData) {
  return apiRequest(`/issues/${issueId}/resolution`, {
    method: "POST",
    body: JSON.stringify(resolutionData),
  });
}

export async function updateIssueResolution(issueId, resolutionData) {
  return apiRequest(`/issues/${issueId}/resolution`, {
    method: "PATCH",
    body: JSON.stringify(resolutionData),
  });
}
