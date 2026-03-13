import { useState, useEffect, useCallback } from "react";
import api from "../api/client";

const BOOKS = [
  { key: "fanduel", name: "FanDuel" },
  { key: "draftkings", name: "DraftKings" },
  { key: "fanatics", name: "Fanatics" },
  { key: "caesars", name: "Caesars" },
  { key: "bet365", name: "Bet365" },
  { key: "thescore_bet", name: "theScore Bet" },
];

function formatOdds(n) {
  if (n == null) return "N/A";
  return n > 0 ? `+${n}` : `${n}`;
}

function formatTime(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export default function OddsFeed() {
  const [odds, setOdds] = useState([]);
  const [sport, setSport] = useState("all");
  const [requestsRemaining, setRequestsRemaining] = useState(null);
  const [fetchedAt, setFetchedAt] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const loadCached = useCallback(async () => {
    try {
      const { data } = await api.get(`/odds?sport=${sport}`);
      setOdds(data.odds || []);
      if (data.requests_remaining != null) setRequestsRemaining(data.requests_remaining);
      if (data.fetched_at) setFetchedAt(data.fetched_at);
      setError(null);
    } catch {
      setError("Failed to load cached odds.");
    }
  }, [sport]);

  useEffect(() => {
    loadCached();
  }, [loadCached]);

  useEffect(() => {
    api.get("/odds/status").then(({ data }) => {
      const latest = data.nba || data.mlb || data.ncaab;
      if (latest?.requests_remaining != null) setRequestsRemaining(latest.requests_remaining);
    }).catch(() => {});
  }, []);

  const handleRefresh = async () => {
    setLoading(true);
    setError(null);
    try {
      const { data } = await api.post(`/odds/refresh?sport=${sport}`);
      setOdds(data.odds || []);
      if (data.requests_remaining != null) setRequestsRemaining(data.requests_remaining);
      if (data.fetched_at) setFetchedAt(data.fetched_at);
    } catch (e) {
      setError(e.response?.data?.detail || "Failed to refresh odds.");
    } finally {
      setLoading(false);
    }
  };

  // Compute best over/under per event for highlighting
  function getBestLines(event) {
    let bestOver = -Infinity;
    let bestUnder = -Infinity;
    for (const bm of event.bookmakers) {
      if (bm.over_odds > bestOver) bestOver = bm.over_odds;
      if (bm.under_odds > bestUnder) bestUnder = bm.under_odds;
    }
    return { bestOver, bestUnder };
  }

  return (
    <div>
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <h1 className="text-2xl font-bold">Odds Feed</h1>
        <div className="flex items-center gap-4">
          {requestsRemaining != null && (
            <span className="bg-gray-700 text-gray-200 text-sm px-3 py-1 rounded-full">
              {requestsRemaining} API calls remaining
            </span>
          )}
          {fetchedAt && (
            <span className="text-gray-400 text-sm">
              Last refresh: {formatTime(fetchedAt)}
            </span>
          )}
        </div>
      </div>

      {/* Controls */}
      <div className="flex flex-wrap items-center gap-3 mb-6">
        {["all", "nba", "mlb", "ncaab"].map((s) => (
          <button
            key={s}
            onClick={() => setSport(s)}
            className={`px-4 py-1.5 rounded text-sm font-medium ${
              sport === s
                ? "bg-blue-600 text-white"
                : "bg-gray-700 text-gray-300 hover:bg-gray-600"
            }`}
          >
            {s === "all" ? "All" : s.toUpperCase()}
          </button>
        ))}
        <button
          onClick={handleRefresh}
          disabled={loading || requestsRemaining === 0}
          className="ml-auto px-5 py-1.5 rounded text-sm font-medium bg-green-600 hover:bg-green-500 disabled:opacity-50 disabled:cursor-not-allowed text-white"
        >
          {loading ? "Refreshing..." : "Refresh Odds"}
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-900/50 border border-red-700 text-red-200 px-4 py-2 rounded mb-4">
          {error}
        </div>
      )}

      {/* Zero API calls warning */}
      {requestsRemaining === 0 && (
        <div className="bg-yellow-900/50 border border-yellow-700 text-yellow-200 px-4 py-2 rounded mb-4">
          No API calls remaining this month. Cached data is still available.
        </div>
      )}

      {/* Table */}
      {odds.length === 0 ? (
        <p className="text-gray-400 mt-8">No odds data. Click Refresh Odds to fetch.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="border-b border-gray-700 text-left">
                <th className="py-2 pr-4 text-gray-300 font-medium">Event</th>
                {BOOKS.map((b) => (
                  <th key={b.key} className="py-2 px-3 text-gray-300 font-medium text-center">
                    {b.name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {odds.map((event) => {
                const { bestOver, bestUnder } = getBestLines(event);
                const bmMap = {};
                for (const bm of event.bookmakers) bmMap[bm.book_key] = bm;

                return (
                  <tr key={event.event_id} className="border-b border-gray-800 hover:bg-gray-800/50">
                    <td className="py-3 pr-4">
                      <div className="font-medium">
                        {event.away_team} @ {event.home_team}
                      </div>
                      <div className="text-gray-500 text-xs">
                        {formatTime(event.commence_time)}
                      </div>
                    </td>
                    {BOOKS.map((b) => {
                      const bm = bmMap[b.key];
                      if (!bm) {
                        return (
                          <td key={b.key} className="py-3 px-3 text-center text-gray-600">
                            N/A
                          </td>
                        );
                      }
                      return (
                        <td key={b.key} className="py-3 px-3 text-center">
                          <div className="text-xs text-gray-500 mb-0.5">{bm.total_line}</div>
                          <span
                            className={
                              bm.over_odds === bestOver
                                ? "text-green-400 font-bold"
                                : "text-gray-200"
                            }
                          >
                            O {formatOdds(bm.over_odds)}
                          </span>
                          <span className="text-gray-600 mx-1">/</span>
                          <span
                            className={
                              bm.under_odds === bestUnder
                                ? "text-green-400 font-bold"
                                : "text-gray-200"
                            }
                          >
                            U {formatOdds(bm.under_odds)}
                          </span>
                        </td>
                      );
                    })}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
