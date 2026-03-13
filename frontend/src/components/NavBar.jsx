import { useState, useEffect } from "react";
import { NavLink } from "react-router-dom";
import api from "../api/client";

const links = [
  { to: "/", label: "Opportunities" },
  { to: "/promos", label: "Promos" },
  { to: "/history", label: "History" },
  { to: "/odds", label: "Odds Feed" },
];

export default function NavBar() {
  const [requestsRemaining, setRequestsRemaining] = useState(null);

  useEffect(() => {
    api.get("/odds/status").then(({ data }) => {
      const latest = data.nba || data.mlb || data.ncaab;
      if (latest?.requests_remaining != null) setRequestsRemaining(latest.requests_remaining);
    }).catch(() => { });
  }, []);

  return (
    <nav className="bg-gray-900 border-b border-gray-800">
      <div className="max-w-7xl mx-auto px-4 flex items-center h-14 gap-8">
        <span className="text-lg font-bold text-white tracking-tight">
          Arb Dashboard
        </span>
        <div className="flex gap-1">
          {links.map(({ to, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `px-3 py-1.5 rounded text-sm font-medium transition-colors ${isActive
                  ? "bg-indigo-600 text-white"
                  : "text-gray-400 hover:text-white hover:bg-gray-800"
                }`
              }
            >
              {label}
            </NavLink>
          ))}
        </div>
        {requestsRemaining != null && (
          <span
            className={`ml-auto text-sm px-3 py-1 rounded-full ${requestsRemaining === 0
              ? "bg-red-900/50 text-red-200"
              : "bg-gray-700 text-gray-200"
              }`}
          >
            {requestsRemaining} API calls remaining
          </span>
        )}
      </div>
    </nav>
  );
}
