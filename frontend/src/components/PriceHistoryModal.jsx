import { useEffect, useState } from "react";
import { X } from "lucide-react";
import { fetchProductHistory } from "../api/client";

export default function PriceHistoryModal({ product, onClose }) {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!product) return;
    let cancelled = false;

    setLoading(true);
    setError("");

    fetchProductHistory(product.id)
      .then((data) => {
        if (!cancelled) setHistory(data.history || []);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || "Failed to load price history.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [product]);

  if (!product) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="history-modal-title"
    >
      <div className="max-h-[85vh] w-full max-w-lg overflow-hidden rounded-2xl bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div>
            <h3 id="history-modal-title" className="text-base font-bold text-slate-900">
              Price History
            </h3>
            <p className="text-xs text-slate-500">{product.name}</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="max-h-[60vh] overflow-y-auto p-5">
          {loading && <p className="text-sm text-slate-500">Loading historical snapshots...</p>}
          {error && <p className="text-sm text-rose-600">{error}</p>}
          {!loading && !error && history.length === 0 && (
            <p className="text-sm text-slate-500">No historical price snapshots recorded yet.</p>
          )}

          {!loading && !error && history.length > 0 && (
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="pb-2">Platform</th>
                  <th className="pb-2">Price</th>
                  <th className="pb-2">Status</th>
                  <th className="pb-2">Recorded</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {history.map((row, idx) => (
                  <tr key={`${row.platform_slug}-${row.recorded_at}-${idx}`}>
                    <td className="py-2.5 font-medium text-slate-900">{row.platform_name}</td>
                    <td className="py-2.5 font-semibold text-slate-900">₹{row.price}</td>
                    <td className="py-2.5">
                      <span
                        className={`rounded-full px-2 py-0.5 text-xs ${
                          row.is_available
                            ? "bg-emerald-50 text-emerald-700"
                            : "bg-rose-50 text-rose-700"
                        }`}
                      >
                        {row.is_available ? "In Stock" : "Out of Stock"}
                      </span>
                    </td>
                    <td className="py-2.5 text-xs text-slate-500">
                      {new Date(row.recorded_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
