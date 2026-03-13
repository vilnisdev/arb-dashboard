import { useState, useEffect, useCallback } from "react";
import { Link } from "react-router-dom";
import api from "../api/client";
import OpportunityCard from "../components/OpportunityCard";

function formatTime(iso) {
  if (!iso) return "";
  // Backend stores UTC but omits the "Z" — ensure JS parses as UTC
  const utcIso = iso.endsWith("Z") || iso.includes("+") ? iso : iso + "Z";
  return new Date(utcIso).toLocaleString([], {
    timeZone: "America/New_York",
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }) + " ET";
}

export default function Opportunities() {
  const [opportunities, setOpportunities] = useState([]);
  const [hasPromos, setHasPromos] = useState(true);
  const [sport, setSport] = useState("all");
  const [arbType, setArbType] = useState("both");
  const [minProfit, setMinProfit] = useState(0);
  const [budget, setBudget] = useState(100);
  const [requestsRemaining, setRequestsRemaining] = useState(null);
  const [fetchedAt, setFetchedAt] = useState(null);
  const [loading, setLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState(null);
  const [maxBudget, setMaxBudget] = useState(null);

  const loadOpportunities = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const { data } = await api.get(
        `/arb/opportunities?sport=${sport}&arb_type=${arbType}&min_profit=${minProfit}`
      );
      setOpportunities(data.opportunities || []);
      setHasPromos(data.has_promos);
      if (data.max_budget != null) setMaxBudget(data.max_budget);
    } catch {
      setError("Failed to load opportunities.");
    } finally {
      setLoading(false);
    }
  }, [sport, arbType, minProfit]);

  useEffect(() => {
    loadOpportunities();
  }, [loadOpportunities]);

  useEffect(() => {
    api.get("/odds/status").then(({ data }) => {
      const latest = data.nba || data.mlb || data.ncaab;
      if (latest?.requests_remaining != null) setRequestsRemaining(latest.requests_remaining);
      if (latest?.fetched_at) setFetchedAt(latest.fetched_at);
    }).catch(() => { });
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    setError(null);
    try {
      const { data } = await api.post(`/odds/refresh?sport=${sport}`);
      if (data.requests_remaining != null) setRequestsRemaining(data.requests_remaining);
      if (data.fetched_at) setFetchedAt(data.fetched_at);
      await loadOpportunities();
    } catch (e) {
      setError(e.response?.data?.detail || "Failed to refresh odds.");
    } finally {
      setRefreshing(false);
    }
  };

  const handleTake = async (opp, cardBudget) => {
    const decA = opp.effective_decimal_a;
    const decB = opp.effective_decimal_b;
    const ratioA = decB / (decA + decB);
    const ratioB = decA / (decA + decB);
    const maxFromA = opp.promo_a?.max_bet ? opp.promo_a.max_bet / ratioA : Infinity;
    const maxFromB = opp.promo_b?.max_bet ? opp.promo_b.max_bet / ratioB : Infinity;
    const cappedBudget = Math.min(cardBudget, maxFromA, maxFromB);
    const stakeA = +(cappedBudget * ratioA).toFixed(2);
    const stakeB = +(cappedBudget * ratioB).toFixed(2);
    const expectedProfit = +(stakeA * decA - cappedBudget).toFixed(2);

    await api.post("/taken", {
      arb_type: opp.arb_type,
      sport: opp.sport,
      event: `${opp.away_team} @ ${opp.home_team}`,
      commence_time: opp.commence_time,
      market: `Totals ${opp.total_line}`,
      book_a: opp.book_a,
      book_a_name: opp.book_a_name,
      book_b: opp.book_b,
      book_b_name: opp.book_b_name,
      side_a: opp.side_a,
      side_b: opp.side_b,
      original_odds_a: opp.original_odds_a,
      original_odds_b: opp.original_odds_b,
      effective_odds_a: opp.effective_odds_a,
      effective_odds_b: opp.effective_odds_b,
      profit_pct: opp.profit_pct,
      stake_a: stakeA,
      stake_b: stakeB,
      total_budget: +cappedBudget.toFixed(2),
      expected_profit: expectedProfit,
      promo_a_id: opp.promo_a?.id || null,
      promo_b_id: opp.promo_b?.id || null,
    });
    await loadOpportunities();
  };

  return (
    <div>
      {/* Top bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <h1 className="text-2xl font-bold">Opportunities</h1>
        <div className="flex items-center gap-4">
          {fetchedAt && (
            <span className="text-gray-400 text-sm">
              Last refresh: {formatTime(fetchedAt)}
            </span>
          )}
        </div>
      </div>

      {/* Filter bar */}
      <div className="flex flex-wrap items-center gap-3 mb-4">
        {["all", "nba", "mlb", "ncaab"].map((s) => (
          <button
            key={s}
            onClick={() => setSport(s)}
            className={`px-4 py-1.5 rounded text-sm font-medium ${sport === s
              ? "bg-blue-600 text-white"
              : "bg-gray-700 text-gray-300 hover:bg-gray-600"
              }`}
          >
            {s === "all" ? "All" : s.toUpperCase()}
          </button>
        ))}

        <span className="text-gray-600 mx-1">|</span>

        {[
          { value: "both", label: "Both" },
          { value: "promo_boost", label: "Promo Boost" },
          { value: "pure", label: "Pure" },
        ].map((t) => (
          <button
            key={t.value}
            onClick={() => setArbType(t.value)}
            className={`px-4 py-1.5 rounded text-sm font-medium ${arbType === t.value
              ? "bg-purple-600 text-white"
              : "bg-gray-700 text-gray-300 hover:bg-gray-600"
              }`}
          >
            {t.label}
          </button>
        ))}

        <span className="text-gray-600 mx-1">|</span>

        <label className="flex items-center gap-2 text-sm text-gray-400">
          Min profit %
          <input
            type="number"
            min="0"
            step="0.5"
            value={minProfit}
            onChange={(e) => setMinProfit(parseFloat(e.target.value) || 0)}
            className="w-20 bg-gray-700 border border-gray-600 rounded px-2 py-1 text-gray-200 text-sm"
          />
        </label>

        <button
          onClick={handleRefresh}
          disabled={refreshing || requestsRemaining === 0}
          className="ml-auto px-5 py-1.5 rounded text-sm font-medium bg-green-600 hover:bg-green-500 disabled:opacity-50 disabled:cursor-not-allowed text-white"
        >
          {refreshing ? "Refreshing..." : "Refresh Odds"}
        </button>
      </div>

      {/* Budget 
      <div className="flex items-center gap-3 mb-6">
        <label className="text-sm text-gray-400">Budget</label>
        <div className="relative">
          <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">$</span>
          <input
            type="number"
            min="1"
            step="10"
            value={budget}
            onChange={(e) => setBudget(parseFloat(e.target.value) || 0)}
            className="w-32 bg-gray-700 border border-gray-600 rounded pl-7 pr-3 py-1.5 text-gray-200 text-sm"
          />
        </div>
        {maxBudget != null && (
          <button
            onClick={() => setBudget(maxBudget)}
            className="text-gray-500 text-sm hover:text-gray-300"
          >
            Max deployable: ${maxBudget} (based on promo limits)
          </button>
        )}
      </div>*/}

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

      {/* No promos prompt */}
      {!hasPromos && arbType !== "pure" && (
        <div className="bg-purple-900/20 border border-purple-800 text-purple-200 px-4 py-3 rounded mb-4">
          Add your promos to unlock promo-boost arb detection{" "}
          <Link to="/promos" className="text-purple-400 underline hover:text-purple-300">
            → Go to Promos
          </Link>
        </div>
      )}

      {/* Results */}
      {loading ? (
        <p className="text-gray-400 mt-8">Loading...</p>
      ) : opportunities.length === 0 ? (
        <p className="text-gray-400 mt-8">No arb opportunities found with current filters.</p>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {opportunities.map((opp, i) => (
            <OpportunityCard key={`${opp.event_id}-${opp.book_a}-${opp.book_b}-${i}`} opportunity={opp} budget={budget} onTake={handleTake} />
          ))}
        </div>
      )}
    </div>
  );
}
