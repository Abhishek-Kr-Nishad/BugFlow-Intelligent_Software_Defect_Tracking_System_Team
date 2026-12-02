
import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { loginUser, logout } from "../services/api";
import "./Login.css";

function Login() {
  const [role, setRole] = useState("developer");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const navigate = useNavigate();

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      const data = await loginUser(email, password);

      if (data.user.role !== role) {
        logout();
        setError("Please select the correct role for this account.");
        return;
      }

      navigate("/dashboard");
    } catch (err) {
      setError(err.message || "Login failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-card">

        <div className="login-logo">
          <h1>BugFlow</h1>
          <span className="logo-dot"></span>
        </div>

        <h2>Welcome Back!</h2>

        <p className="login-subtitle">
          Login to manage your software issues
        </p>

        <form onSubmit={handleSubmit}>

          <div className="form-group">
            <label htmlFor="role">Login As</label>

            <select
              id="role"
              value={role}
              onChange={(event) => setRole(event.target.value)}
              required
            >
              <option value="developer">Developer</option>
              <option value="admin">Admin</option>
              <option value="project_manager">Project Manager</option>
              <option value="tester">Tester</option>
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="email">Email Address</label>

            <input
              id="email"
              type="email"
              placeholder="Enter your email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="password">Password</label>

            <input
              id="password"
              type="password"
              placeholder="Enter your password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </div>

          <div className="login-options">
            <label className="remember-label">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(event) => setRememberMe(event.target.checked)}
              />
              Remember Me
            </label>

            <a href="#" onClick={(event) => event.preventDefault()}>
              Forgot Password?
            </a>
          </div>

          {error && (
            <p role="alert" style={{ color: "red", marginBottom: "12px" }}>
              {error}
            </p>
          )}

          <button
            type="submit"
            className="login-button"
            disabled={loading}
          >
            {loading ? "Logging in..." : `Login as ${role}`}
          </button>

        </form>

        <div className="login-divider">
          <span></span>
          <p>BUGFLOW</p>
          <span></span>
        </div>

        <p className="login-footer">
          Intelligent Defect Tracking System
        </p>

        <p className="login-footer">
          Don't have an account? <Link to="/register">Create Account</Link>
        </p>

      </div>
    </div>
  );
}

export default Login;
