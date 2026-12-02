
import { NavLink, useNavigate } from "react-router-dom";
import { getUser, logout } from "../services/api";
import "./Sidebar.css";

function Sidebar() {
  const navigate = useNavigate();

  const user = getUser();
  const role = user?.role || "developer";
  const userName = user?.name || "User";

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <aside className="dashboard-sidebar">
      {/* Brand */}
      <div className="sidebar-brand">
        <span className="brand-symbol">ðŸ</span>
        <span>BugFlow</span>
      </div>

      {/* Menu heading */}
      <p className="sidebar-label">WORKSPACE</p>

      {/* Navigation */}
      <nav className="dashboard-navigation">
        <NavLink
          to="/dashboard"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <span>âŒ‚</span>
          Dashboard
        </NavLink>

        <NavLink
          to="/issues"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <span>â–¤</span>
          Issues
        </NavLink>

        <NavLink
          to="/create-issue"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <span>ï¼‹</span>
          Create Issue
        </NavLink>

        <NavLink
          to="/sprints"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <span>â—·</span>
          Sprints
        </NavLink>

        <NavLink
          to="/releases"
          className={({ isActive }) =>
            isActive ? "sidebar-link active" : "sidebar-link"
          }
        >
          <span>â—‡</span>
          Releases
        </NavLink>
      </nav>

      {/* Bottom user section */}
      <div className="sidebar-bottom">
        <div className="sidebar-user">
          <div className="user-avatar">
            {userName.charAt(0).toUpperCase()}
          </div>

          <div>
            <strong>{userName}</strong>
            <span>{role.replace("_", " ")}</span>
          </div>
        </div>

        <button
          type="button"
          className="sidebar-link logout-link"
          onClick={handleLogout}
        >
          <span>â†ª</span>
          Logout
        </button>
      </div>
    </aside>
  );
}

export default Sidebar;
