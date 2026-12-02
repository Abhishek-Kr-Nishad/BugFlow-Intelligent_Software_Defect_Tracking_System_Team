
import { Link } from "react-router-dom";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from "recharts";

import "./Dashboard.css";

// Demo data for issue trend
const trendData = [
  { day: "Mon", created: 10, resolved: 6 },
  { day: "Tue", created: 14, resolved: 9 },
  { day: "Wed", created: 17, resolved: 10 },
  { day: "Thu", created: 15, resolved: 8 },
  { day: "Fri", created: 11, resolved: 7 },
  { day: "Sat", created: 14, resolved: 9 },
  { day: "Sun", created: 16, resolved: 10 },
];

// Demo data for issue distribution
const distributionData = [
  { name: "Open", value: 8, color: "#7c3aed" },
  { name: "In Progress", value: 7, color: "#3b82f6" },
  { name: "Resolved", value: 6, color: "#10b981" },
  { name: "Critical", value: 3, color: "#f59e0b" },
];

// Demo issues
const issues = [
  {
    id: "BUG-1018",
    title: "Login page not responding",
    priority: "Critical",
    status: "In Progress",
  },
  {
    id: "BUG-1020",
    title: "Dashboard data not loading",
    priority: "High",
    status: "Open",
  },
  {
    id: "BUG-1023",
    title: "Profile update fails",
    priority: "Medium",
    status: "In Progress",
  },
  {
    id: "BUG-1024",
    title: "Search returns incorrect results",
    priority: "Medium",
    status: "Open",
  },
  {
    id: "BUG-1025",
    title: "Export feature throws error",
    priority: "High",
    status: "Open",
  },
];

// Demo activity data
const activities = [
  {
    title: "Issue BUG-1024 created",
    time: "2 hours ago",
    label: "New",
    type: "new",
  },
  {
    title: "Status changed to In Progress",
    time: "3 hours ago",
    label: "Update",
    type: "update",
  },
  {
    title: "Comment added by Priya Verma",
    message: '"Please check this issue."',
    time: "4 hours ago",
    label: "Comment",
    type: "comment",
  },
  {
    title: "Issue BUG-1018 resolved",
    time: "5 hours ago",
    label: "Resolved",
    type: "resolved",
  },
];

function Dashboard() {
  return (
    <div className="dashboard-content">
      {/* Summary cards */}
      <section className="dashboard-stats">
        <div className="dashboard-stat-card">
          <div className="stat-icon purple">🐞</div>
          <div className="stat-content">
            <p>Total Issues</p>
            <h3>24</h3>
            <span className="stat-change">↑ 12%</span>
          </div>
          <div className="mini-chart purple-mini">
            <svg viewBox="0 0 100 40" preserveAspectRatio="none">
              <path d="M0 35 C15 25 18 30 30 20 S45 25 60 12 S80 20 100 2" />
            </svg>
          </div>
        </div>

        <div className="dashboard-stat-card">
          <div className="stat-icon blue">✓</div>
          <div className="stat-content">
            <p>Open</p>
            <h3>8</h3>
            <span className="stat-change">↑ 8%</span>
          </div>
          <div className="mini-chart blue-mini">
            <svg viewBox="0 0 100 40" preserveAspectRatio="none">
              <path d="M0 35 C15 28 20 32 35 20 S50 25 65 12 S85 18 100 3" />
            </svg>
          </div>
        </div>

        <div className="dashboard-stat-card">
          <div className="stat-icon orange">◷</div>
          <div className="stat-content">
            <p>In Progress</p>
            <h3>7</h3>
            <span className="stat-change">↑ 8%</span>
          </div>
          <div className="mini-chart orange-mini">
            <svg viewBox="0 0 100 40" preserveAspectRatio="none">
              <path d="M0 35 C15 25 18 30 30 20 S45 25 60 12 S80 20 100 2" />
            </svg>
          </div>
        </div>

        <div className="dashboard-stat-card">
          <div className="stat-icon green">✓</div>
          <div className="stat-content">
            <p>Resolved</p>
            <h3>6</h3>
            <span className="stat-change">↑ 14%</span>
          </div>
          <div className="mini-chart green-mini">
            <svg viewBox="0 0 100 40" preserveAspectRatio="none">
              <path d="M0 35 C15 25 18 30 30 20 S45 25 60 12 S80 20 100 2" />
            </svg>
          </div>
        </div>
      </section>

      {/* Charts */}
      <section className="dashboard-chart-grid">
        <div className="dashboard-panel trend-panel">
          <div className="panel-heading">
            <h2>▥ &nbsp; Issues Trend</h2>
            <span className="chart-period">Last 7 Days⌄</span>
          </div>

          <div className="trend-legend">
            <span>
              <i className="legend-dot created-dot" /> Created
            </span>
            <span>
              <i className="legend-dot resolved-dot" /> Resolved
            </span>
          </div>

          <div className="trend-chart">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={trendData}
                margin={{ top: 10, right: 12, left: 0, bottom: 0 }}
              >
                <CartesianGrid stroke="#eceaf5" vertical={true} />
                <XAxis
                  dataKey="day"
                  tick={{ fill: "#77718f", fontSize: 12 }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  domain={[0, 20]}
                  tick={{ fill: "#77718f", fontSize: 12 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="created"
                  name="Created"
                  stroke="#7c3aed"
                  strokeWidth={3}
                  dot={{ r: 4, fill: "#7c3aed" }}
                  activeDot={{ r: 6 }}
                />
                <Line
                  type="monotone"
                  dataKey="resolved"
                  name="Resolved"
                  stroke="#3b82f6"
                  strokeWidth={3}
                  dot={{ r: 4, fill: "#3b82f6" }}
                  activeDot={{ r: 6 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="dashboard-panel distribution-panel">
          <div className="panel-heading">
            <h2>◔ &nbsp; Issue Distribution</h2>
          </div>

          <div className="distribution-content">
            <div className="donut-chart">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={distributionData}
                    dataKey="value"
                    nameKey="name"
                    innerRadius="58%"
                    outerRadius="85%"
                    paddingAngle={2}
                    stroke="none"
                  >
                    {distributionData.map((item) => (
                      <Cell key={item.name} fill={item.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>

              <div className="donut-center">
                <strong>24</strong>
                <span>Total</span>
              </div>
            </div>

            <div className="distribution-legend">
              {distributionData.map((item) => (
                <div className="distribution-legend-row" key={item.name}>
                  <span>
                    <i style={{ background: item.color }} />
                    {item.name}
                  </span>
                  <strong>
                    {((item.value / 24) * 100).toFixed(1)}%
                  </strong>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Work queue and activity */}
      <section className="dashboard-bottom-grid">
        <div className="dashboard-panel work-queue-panel">
          <div className="panel-heading">
            <h2>☷ &nbsp; My Work Queue</h2>
            <Link to="/issues">View All →</Link>
          </div>

          <div className="dashboard-table-wrapper">
            <table className="dashboard-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Title</th>
                  <th>Priority</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {issues.map((issue) => (
                  <tr key={issue.id}>
                    <td className="issue-id">{issue.id}</td>
                    <td>{issue.title}</td>
                    <td>
                      <span
                        className={`priority-tag ${issue.priority.toLowerCase()}`}
                      >
                        {issue.priority}
                      </span>
                    </td>
                    <td>
                      <span
                        className={`status-tag ${
                          issue.status === "In Progress"
                            ? "in-progress"
                            : "open"
                        }`}
                      >
                        {issue.status}
                      </span>
                    </td>
                    <td>
                      <Link
                        className="view-issue-button"
                        to={`/issues/${issue.id}`}
                      >
                        View
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="dashboard-panel recent-activity-panel">
          <div className="panel-heading">
            <h2>ϟ &nbsp; Recent Activity</h2>
            <Link to="/issues">View All →</Link>
          </div>

          <div className="activity-timeline">
            {activities.map((activity, index) => (
              <div className="timeline-item" key={index}>
                <span className="timeline-dot" />

                <div className="timeline-content">
                  <strong>{activity.title}</strong>
                  {activity.message && <p>{activity.message}</p>}
                  <small>{activity.time}</small>
                </div>

                <span className={`activity-label ${activity.type}`}>
                  {activity.label}
                </span>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}

export default Dashboard;
