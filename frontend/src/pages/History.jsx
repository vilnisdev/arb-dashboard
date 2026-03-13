import { useState, useEffect, useCallback } from "react";
import api from "../api/client";

const TABS = [
  { value: null, label: "All" },
  { value: "live", label: "Live" },
  { value: "settled", label: "Settled" },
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

function formatDate(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleDateString([], {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export default function History() {
  const [records, setRecords] = useState([]);
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [settlingId, setSettlingId] = useState(null);
  const [profitInput, setProfitInput] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = status ? `?status=${status}` : "";
      const { data } = await api.get(`/taken${params}`);
      setRecords(data.taken || []);
      setError(null);
    } catch {
      setError("Failed to load history.");
    } finally {
      setLoading(false);
    }
  }, [status]);

  useEffect(() => {
    load();
  }, [load]);

  const handleSettle = async (id) => {
    const val = parseFloat(profitInput);
    if (isNaN(val)) return;
    try {
      await api.patch(`/taken/${id}/settle`, { actual_profit: val });
      setSettlingId(null);
      setProfitInput("");
      load();
    } catch {
      setError("Failed to settle.");
    }
  };

  // Stats
  const liveCount = records.filter((r) => r.status === "live").length;
  const totalExpected = records.reduce((s, r) => s + (r.expected_profit || 0), 0);
  const settledRecords = records.filter((r) => r.status === "settled");
  const totalActual = settledRecords.reduce((s, r) => s + (r.actual_profit || 0), 0);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">History</h1>

      {/* Filter tabs */}
      <div className="flex gap-2 mb-4">
        {TABS.map((t) => (
          <button
            key={t.label}
            onClick={() => setStatus(t.value)}
            className={`px-4 py-1.5 rounded text-sm font-medium ${
              status === t.value
                ? "bg-indigo-600 text-white"
                : "bg-gray-700 text-gray-300 hover:bg-gray-600"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Summary stats */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        <div className="bg-gray-800/50 border border-gray-700 rounded-lg px-4 py-3">
          <div className="text-gray-500 text-xs mb-1">Live Bets</div>
          <div className="text-xl font-bold text-amber-400">{liveCount}</div>
        </div>
        <div className="bg-gray-800/50 border border-gray-700 rounded-lg px-4 py-3">
          <div className="text-gray-500 text-xs mb-1">Expected Profit</div>
          <div className="text-xl font-bold text-blue-400">${totalExpected.toFixed(2)}</div>
        </div>
        <div className="bg-gray-800/50 border border-gray-700 rounded-lg px-4 py-3">
          <div className="text-gray-500 text-xs mb-1">Actual Profit</div>
          <div
            className={`text-xl font-bold ${
              totalActual >= 0 ? "text-green-400" : "text-red-400"
            }`}
          >
            ${totalActual.toFixed(2)}
          </div>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-900/50 border border-red-700 text-red-200 px-4 py-2 rounded mb-4">
          {error}
        </div>
      )}

      {/* Records */}
      {loading ? (
        <p className="text-gray-400">Loading...</p>
      ) : records.length === 0 ? (
        <p className="text-gray-400">No taken opportunities yet.</p>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {records.map((r) => (
            <div
              key={r.id}
              className="bg-gray-800/50 border border-gray-700 rounded-lg p-5"
            >
              {/* Header */}
              <div className="flex items-start justify-between mb-2">
                <div>
                  <div className="font-medium text-gray-100">{r.event}</div>
                  <div className="text-gray-500 text-xs mt-0.5">
                    {formatTime(r.commence_time)}
                  </div>
                </div>
                <span
                  className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                    r.status === "live"
                      ? "bg-amber-900/50 text-amber-300"
                      : "bg-green-900/50 text-green-300"
                  }`}
                >
                  {r.status === "live" ? "Live" : "Settled"}
                </span>
              </div>

              {/* Market */}
              {r.market && (
                <div className="text-sm text-gray-400 mb-3">{r.market}</div>
              )}

              {/* Sides */}
              <div className="space-y-2 mb-3">
                <div className="flex items-center justify-between bg-gray-900/50 rounded px-3 py-2 text-sm">
                  <div className="flex items-center gap-2">
                    <span className="text-gray-400 font-medium w-24 truncate">
                      {r.book_a_name}
                    </span>
                    <span className="text-gray-500">{r.side_a}</span>
                  </div>
                  <span className="text-white font-medium">
                    {formatOdds(r.effective_odds_a)}
                  </span>
                </div>
                <div className="flex items-center justify-between bg-gray-900/50 rounded px-3 py-2 text-sm">
                  <div className="flex items-center gap-2">
                    <span className="text-gray-400 font-medium w-24 truncate">
                      {r.book_b_name}
                    </span>
                    <span className="text-gray-500">{r.side_b}</span>
                  </div>
                  <span className="text-white font-medium">
                    {formatOdds(r.effective_odds_b)}
                  </span>
                </div>
              </div>

              {/* Stakes & profit */}
              <div className="grid grid-cols-3 gap-3 text-sm mb-3">
                <div className="bg-gray-800 rounded px-3 py-2">
                  <div className="text-gray-500 text-xs mb-0.5">Stake A</div>
                  <div className="font-medium">${r.stake_a.toFixed(2)}</div>
                </div>
                <div className="bg-gray-800 rounded px-3 py-2">
                  <div className="text-gray-500 text-xs mb-0.5">Stake B</div>
                  <div className="font-medium">${r.stake_b.toFixed(2)}</div>
                </div>
                <div className="bg-gray-800 rounded px-3 py-2">
                  <div className="text-gray-500 text-xs mb-0.5">Expected</div>
                  <div className="font-bold text-blue-400">
                    ${r.expected_profit.toFixed(2)}
                  </div>
                </div>
              </div>

              {/* Settlement */}
              {r.status === "settled" ? (
                <div className="flex items-center justify-between bg-gray-900/50 rounded px-3 py-2 text-sm">
                  <div>
                    <span className="text-gray-500">Actual profit: </span>
                    <span
                      className={`font-bold ${
                        r.actual_profit >= 0 ? "text-green-400" : "text-red-400"
                      }`}
                    >
                      ${r.actual_profit.toFixed(2)}
                    </span>
                  </div>
                  <span className="text-gray-600 text-xs">
                    {formatDate(r.settled_at)}
                  </span>
                </div>
              ) : settlingId === r.id ? (
                <div className="flex items-center gap-2">
                  <div className="relative flex-1">
                    <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">
                      $
                    </span>
                    <input
                      type="number"
                      step="0.01"
                      value={profitInput}
                      onChange={(e) => setProfitInput(e.target.value)}
                      placeholder="Actual profit"
                      className="w-full bg-gray-700 border border-gray-600 rounded pl-7 pr-3 py-1.5 text-gray-200 text-sm"
                      autoFocus
                    />
                  </div>
                  <button
                    onClick={() => handleSettle(r.id)}
                    className="px-4 py-1.5 rounded text-sm font-medium bg-green-600 hover:bg-green-500 text-white"
                  >
                    Confirm
                  </button>
                  <button
                    onClick={() => {
                      setSettlingId(null);
                      setProfitInput("");
                    }}
                    className="px-3 py-1.5 rounded text-sm text-gray-400 hover:text-gray-200"
                  >
                    Cancel
                  </button>
                </div>
              ) : (
                <button
                  onClick={() => {
                    setSettlingId(r.id);
                    setProfitInput(r.expected_profit.toFixed(2));
                  }}
                  className="w-full py-2 rounded text-sm font-semibold bg-amber-600 hover:bg-amber-500 text-white transition-colors"
                >
                  Settle
                </button>
              )}

              {/* Taken date */}
              <div className="text-gray-600 text-xs mt-2 text-right">
                Taken {formatDate(r.taken_at)}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
