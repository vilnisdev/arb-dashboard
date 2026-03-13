import { useState } from "react";
import api from "../api/client";

const BOOKS = [
  { key: "fanduel", name: "FanDuel" },
  { key: "draftkings", name: "DraftKings" },
  { key: "fanatics", name: "Fanatics" },
  { key: "caesars", name: "Caesars" },
  { key: "bet365", name: "Bet365" },
  { key: "thescore_bet", name: "theScore Bet" },
];

const SPORTS = [
  { key: "", label: "Any" },
  { key: "nba", label: "NBA" },
  { key: "mlb", label: "MLB" },
  { key: "ncaab", label: "NCAAB" },
];

const INITIAL = {
  user_name: "",
  book: "fanduel",
  promo_type: "boost_pct",
  value: "",
  max_bet: "",
  expiry_date: "",
  sport_restriction: "",
  notes: "",
};

export default function PromoForm({ onCreated }) {
  const [form, setForm] = useState(INITIAL);
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const set = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);

    const body = {
      user_name: form.user_name,
      book: form.book,
      promo_type: form.promo_type,
      sport_restriction: form.sport_restriction || null,
      notes: form.notes || null,
      max_bet: form.max_bet ? Number(form.max_bet) : null,
      expiry_date: form.expiry_date || null,
    };

    if (form.promo_type === "boost_pct") {
      body.boost_pct = Number(form.value);
    } else {
      body.free_bet_amount = Number(form.value);
    }

    try {
      await api.post("/promos", body);
      setForm(INITIAL);
      onCreated?.();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to create promo");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-gray-800 rounded-lg p-4 mb-6 border border-gray-700"
    >
      <h2 className="text-lg font-semibold mb-3">Add Promo</h2>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-3">
        {/* Boost Name */}
        <div>
          <label className="block text-xs text-gray-400 mb-1">Boost Name</label>
          <input
            type="text"
            value={form.user_name}
            onChange={set("user_name")}
            placeholder="Optional"
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm text-gray-100 focus:outline-none focus:border-blue-500"
          />
        </div>

        {/* Book */}
        <div>
          <label className="block text-xs text-gray-400 mb-1">Book</label>
          <select
            value={form.book}
            onChange={set("book")}
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm text-gray-100 focus:outline-none focus:border-blue-500"
          >
            {BOOKS.map((b) => (
              <option key={b.key} value={b.key}>
                {b.name}
              </option>
            ))}
          </select>
        </div>

        {/* Promo Type */}
        <div>
          <label className="block text-xs text-gray-400 mb-1">Type</label>
          <select
            value={form.promo_type}
            onChange={set("promo_type")}
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm text-gray-100 focus:outline-none focus:border-blue-500"
          >
            <option value="boost_pct">Profit Boost %</option>
            <option value="free_bet">Free Bet $</option>
          </select>
        </div>

        {/* Value */}
        <div>
          <label className="block text-xs text-gray-400 mb-1">
            {form.promo_type === "boost_pct" ? "Boost %" : "Amount $"}
          </label>
          <input
            type="number"
            min="0"
            step="any"
            value={form.value}
            onChange={set("value")}
            required
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm text-gray-100 focus:outline-none focus:border-blue-500"
          />
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-3">
        {/* Max Bet */}
        <div>
          <label className="block text-xs text-gray-400 mb-1">
            Max Bet ($)
          </label>
          <input
            type="number"
            min="0"
            step="any"
            value={form.max_bet}
            onChange={set("max_bet")}
            placeholder="Optional"
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm text-gray-100 placeholder-gray-500 focus:outline-none focus:border-blue-500"
          />
        </div>

        {/* Expiry Date */}
        <div>
          <label className="block text-xs text-gray-400 mb-1">
            Expiry Date
          </label>
          <input
            type="date"
            value={form.expiry_date}
            onChange={set("expiry_date")}
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm text-gray-100 focus:outline-none focus:border-blue-500"
          />
        </div>

        {/* Sport Restriction */}
        <div>
          <label className="block text-xs text-gray-400 mb-1">Sport</label>
          <select
            value={form.sport_restriction}
            onChange={set("sport_restriction")}
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm text-gray-100 focus:outline-none focus:border-blue-500"
          >
            {SPORTS.map((s) => (
              <option key={s.key} value={s.key}>
                {s.label}
              </option>
            ))}
          </select>
        </div>

        {/* Notes */}
        <div>
          <label className="block text-xs text-gray-400 mb-1">Notes</label>
          <input
            type="text"
            value={form.notes}
            onChange={set("notes")}
            placeholder="Optional"
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm text-gray-100 placeholder-gray-500 focus:outline-none focus:border-blue-500"
          />
        </div>
      </div>

      {error && (
        <div className="bg-red-900/50 border border-red-700 text-red-200 px-3 py-1.5 rounded text-sm mb-3">
          {error}
        </div>
      )}

      <button
        type="submit"
        disabled={submitting}
        className="px-5 py-1.5 rounded text-sm font-medium bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed text-white"
      >
        {submitting ? "Adding..." : "Add Promo"}
      </button>
    </form>
  );
}
