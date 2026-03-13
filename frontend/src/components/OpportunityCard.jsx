import { useState } from "react";
import StakeCalculator from "./StakeCalculator";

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

export default function OpportunityCard({ opportunity, budget, onTake }) {
  const o = opportunity;
  const [taken, setTaken] = useState(false);
  const [loading, setLoading] = useState(false);
  const profitColor =
    o.profit_pct > 3 ? "text-green-400" : o.profit_pct >= 1 ? "text-yellow-400" : "text-gray-300";

  const handleLockIn = async () => {
    if (taken || loading) return;
    setLoading(true);
    try {
      await onTake(o, budget);
      setTaken(true);
    } catch {
      // parent handles error
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-5">
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div>
          <div className="font-medium text-gray-100">
            {o.away_team} @ {o.home_team}
          </div>
          <div className="text-gray-500 text-xs mt-0.5">{formatTime(o.commence_time)}</div>
        </div>
        <div className="text-right">
          <div className={`text-2xl font-bold ${profitColor}`}>{o.profit_pct}%</div>
          <div className="text-gray-500 text-xs">guaranteed profit</div>
        </div>
      </div>

      {/* Market line */}
      <div className="text-sm text-gray-400 mb-3">
        Total Points — {o.side_a}/{o.side_b} {o.total_line}
        {o.arb_type === "promo_boost" && (
          <span className="ml-2 text-xs bg-purple-900/50 text-purple-300 px-2 py-0.5 rounded-full">
            Promo Boost
          </span>
        )}
        {o.arb_type === "pure" && (
          <span className="ml-2 text-xs bg-blue-900/50 text-blue-300 px-2 py-0.5 rounded-full">
            Pure Arb
          </span>
        )}
      </div>

      {/* Sides */}
      <div className="space-y-2 mb-4">
        <div className="flex items-center justify-between bg-gray-900/50 rounded px-3 py-2 text-sm">
          <div className="flex items-center gap-2">
            <span className="text-gray-400 font-medium w-24 truncate">{o.book_a_name}</span>
            <span className="text-gray-500">{o.side_a}</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-gray-500">{formatOdds(o.original_odds_a)}</span>
            <span className="text-gray-600">→</span>
            <span className="text-white font-medium">{formatOdds(o.effective_odds_a)}</span>
            {o.promo_a && (
              <span className="text-xs text-purple-400">+{o.promo_a.boost_pct}%</span>
            )}
          </div>
        </div>
        <div className="flex items-center justify-between bg-gray-900/50 rounded px-3 py-2 text-sm">
          <div className="flex items-center gap-2">
            <span className="text-gray-400 font-medium w-24 truncate">{o.book_b_name}</span>
            <span className="text-gray-500">{o.side_b}</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-gray-500">{formatOdds(o.original_odds_b)}</span>
            <span className="text-gray-600">→</span>
            <span className="text-white font-medium">{formatOdds(o.effective_odds_b)}</span>
            {o.promo_b && (
              <span className="text-xs text-purple-400">+{o.promo_b.boost_pct}%</span>
            )}
          </div>
        </div>
      </div>

      {/* Stakes */}
      <StakeCalculator
        decimalA={o.effective_decimal_a}
        decimalB={o.effective_decimal_b}
        budget={budget}
        maxBetA={o.promo_a?.max_bet}
        maxBetB={o.promo_b?.max_bet}
        bookAName={o.book_a_name}
        bookBName={o.book_b_name}
      />

      {/* Lock In */}
      <button
        onClick={handleLockIn}
        disabled={taken || loading}
        className={`mt-3 w-full py-2 rounded text-sm font-semibold transition-colors ${
          taken
            ? "bg-gray-600 text-gray-300 cursor-default"
            : "bg-green-600 hover:bg-green-500 text-white"
        } disabled:opacity-60`}
      >
        {taken ? "Locked ✓" : loading ? "Locking..." : "Lock In"}
      </button>
    </div>
  );
}
