import { useState, useEffect, useCallback } from "react";
import api from "../api/client";
import PromoForm from "../components/PromoForm";

const BOOK_NAMES = {
  fanduel: "FanDuel",
  draftkings: "DraftKings",
  fanatics: "Fanatics",
  caesars: "Caesars",
  bet365: "Bet365",
  thescore_bet: "theScore Bet",
};

function isExpired(expiryDate) {
  if (!expiryDate) return false;
  return new Date(expiryDate) < new Date();
}

function formatDate(iso) {
  if (!iso) return "-";
  return new Date(iso).toLocaleDateString([], {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export default function Promos() {
  const [promos, setPromos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadPromos = useCallback(async () => {
    try {
      const { data } = await api.get("/promos");
      setPromos(data.promos || []);
      setError(null);
    } catch {
      setError("Failed to load promos.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadPromos();
  }, [loadPromos]);

  const handleDelete = async (id) => {
    try {
      await api.delete(`/promos/${id}`);
      loadPromos();
    } catch {
      setError("Failed to delete promo.");
    }
  };

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Promos</h1>

      <PromoForm onCreated={loadPromos} />

      {error && (
        <div className="bg-red-900/50 border border-red-700 text-red-200 px-4 py-2 rounded mb-4">
          {error}
        </div>
      )}

      {loading ? (
        <p className="text-gray-400">Loading...</p>
      ) : promos.length === 0 ? (
        <p className="text-gray-400">No promos yet. Add one above.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="border-b border-gray-700 text-left">
                <th className="py-2 pr-3 text-gray-300 font-medium">Boost Name</th>
                <th className="py-2 px-3 text-gray-300 font-medium">Book</th>
                <th className="py-2 px-3 text-gray-300 font-medium">Type</th>
                <th className="py-2 px-3 text-gray-300 font-medium">Value</th>
                <th className="py-2 px-3 text-gray-300 font-medium">Max Bet</th>
                <th className="py-2 px-3 text-gray-300 font-medium">Sport</th>
                <th className="py-2 px-3 text-gray-300 font-medium">Expiry</th>
                <th className="py-2 px-3 text-gray-300 font-medium">Notes</th>
                <th className="py-2 pl-3 text-gray-300 font-medium"></th>
              </tr>
            </thead>
            <tbody>
              {promos.filter((p) => !p.used_at).map((p) => {
                const expired = isExpired(p.expiry_date);
                const rowClass = expired
                  ? "border-b border-gray-800 text-gray-600 line-through"
                  : "border-b border-gray-800 hover:bg-gray-800/50";

                return (
                  <tr key={p.id} className={rowClass}>
                    <td className="py-2.5 pr-3">{p.user_name || "-"}</td>
                    <td className="py-2.5 px-3">
                      {BOOK_NAMES[p.book] || p.book}
                    </td>
                    <td className="py-2.5 px-3">
                      {p.promo_type === "boost_pct" ? "Boost" : "Free Bet"}
                    </td>
                    <td className="py-2.5 px-3">
                      {p.promo_type === "boost_pct"
                        ? `${p.boost_pct}%`
                        : `$${p.free_bet_amount}`}
                    </td>
                    <td className="py-2.5 px-3">
                      {p.max_bet ? `$${p.max_bet}` : "-"}
                    </td>
                    <td className="py-2.5 px-3">
                      {p.sport_restriction
                        ? p.sport_restriction.toUpperCase()
                        : "Any"}
                    </td>
                    <td className="py-2.5 px-3">{formatDate(p.expiry_date)}</td>
                    <td className="py-2.5 px-3 text-gray-400 max-w-[200px] truncate">
                      {p.notes || "-"}
                    </td>
                    <td className="py-2.5 pl-3">
                      <button
                        onClick={() => handleDelete(p.id)}
                        className="text-red-400 hover:text-red-300 text-xs font-medium"
                      >
                        Delete
                      </button>
                    </td>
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
