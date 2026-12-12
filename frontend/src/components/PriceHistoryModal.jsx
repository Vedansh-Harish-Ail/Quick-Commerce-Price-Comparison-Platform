import { useEffect, useMemo, useState } from "react";
import { X } from "lucide-react";
import { fetchProductHistory } from "../api/client";

const PLATFORM_COLORS = {
  blinkit: { stroke: "#D97706", label: "Blinkit", dotClass: "bg-amber-500" },
  zepto: { stroke: "#7E22CE", label: "Zepto", dotClass: "bg-purple-700" },
};

function PriceTrendChart({ history }) {
  const chartData = useMemo(() => {
    if (!history || history.length === 0) return null;

    // Sort chronologically for left-to-right time axis
    const sorted = [...history].sort(
      (a, b) => new Date(a.recorded_at) - new Date(b.recorded_at)
    );
    const prices = sorted.map((d) => Number(d.price));
    const rawMin = Math.min(...prices);
    const rawMax = Math.max(...prices);
    const pad = rawMax === rawMin ? 2 : Math.max(1, (rawMax - rawMin) * 0.2);
    const minY = Math.floor(rawMin - pad);
    const maxY = Math.ceil(rawMax + pad);

    // Unique sorted timestamps for X positions
    const timestamps = Array.from(
      new Set(sorted.map((d) => new Date(d.recorded_at).getTime()))
    ).sort((a, b) => a - b);

    const width = 460;
    const height = 180;
    const leftPad = 44;
    const rightPad = 18;
    const topPad = 16;
    const bottomPad = 28;
    const plotW = width - leftPad - rightPad;
    const plotH = height - topPad - bottomPad;

    const getX = (ts) => {
      if (timestamps.length <= 1) return leftPad + plotW / 2;
      const idx = timestamps.indexOf(ts);
      return leftPad + (idx / (timestamps.length - 1)) * plotW;
    };

    const getY = (price) => {
      if (maxY === minY) return topPad + plotH / 2;
      return topPad + ((maxY - price) / (maxY - minY)) * plotH;
    };

    const series = {};
    for (const row of sorted) {
      if (!series[row.platform_slug]) series[row.platform_slug] = [];
      const ts = new Date(row.recorded_at).getTime();
      series[row.platform_slug].push({
        x: getX(ts),
        y: getY(Number(row.price)),
        price: Number(row.price),
        dateLabel: new Date(row.recorded_at).toLocaleDateString(undefined, {
          day: "numeric",
          month: "short",
        }),
        fullDate: new Date(row.recorded_at).toLocaleString(),
        platformName: row.platform_name,
      });
    }

    const availablePrices = sorted
      .filter((d) => d.is_available)
      .map((d) => Number(d.price));
    const minPrice =
      availablePrices.length > 0 ? Math.min(...availablePrices) : rawMin;

    const midY = Math.round((minY + maxY) / 2);
    const yTicks = [
      { value: maxY, y: getY(maxY) },
      { value: midY, y: getY(midY) },
      { value: minY, y: getY(minY) },
    ];

    const xTicks = timestamps.map((ts) => ({
      x: getX(ts),
      label: new Date(ts).toLocaleDateString(undefined, {
        day: "numeric",
        month: "short",
      }),
    }));

    return { width, height, leftPad, rightPad, series, yTicks, xTicks, minPrice };
  }, [history]);

  if (!chartData) return null;

  return (
    <div className="mb-5 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
      <div className="mb-2 flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wide text-slate-600">
          Price Trend
        </span>
        <div className="flex items-center gap-3 text-xs font-medium text-slate-700">
          {Object.keys(chartData.series).map((slug) => {
            const cfg = PLATFORM_COLORS[slug] || {
              label: slug,
              dotClass: "bg-slate-600",
            };
            return (
              <span key={slug} className="inline-flex items-center gap-1.5">
                <span className={`h-2.5 w-2.5 rounded-full ${cfg.dotClass}`} />
                {cfg.label}
              </span>
            );
          })}
        </div>
      </div>

      <svg
        viewBox={`0 0 ${chartData.width} ${chartData.height}`}
        className="h-44 w-full overflow-visible"
        role="img"
        aria-label="Platform price history line chart"
      >
        {/* Horizontal Y-axis gridlines */}
        {chartData.yTicks.map((tick, i) => (
          <g key={i}>
            <line
              x1={chartData.leftPad}
              x2={chartData.width - chartData.rightPad}
              y1={tick.y}
              y2={tick.y}
              stroke="#E2E8F0"
              strokeDasharray="3 3"
            />
            <text
              x={chartData.leftPad - 8}
              y={tick.y + 4}
              textAnchor="end"
              fontSize="10"
              fill="#64748B"
            >
              ₹{tick.value}
            </text>
          </g>
        ))}

        {/* X-axis date labels */}
        {chartData.xTicks.map((tick, i) => (
          <text
            key={i}
            x={tick.x}
            y={chartData.height - 6}
            textAnchor="middle"
            fontSize="10"
            fill="#64748B"
          >
            {tick.label}
          </text>
        ))}

        {/* Lines & data points per platform */}
        {Object.entries(chartData.series).map(([slug, points]) => {
          const stroke = PLATFORM_COLORS[slug]?.stroke || "#334155";
          const polylinePoints = points.map((p) => `${p.x},${p.y}`).join(" ");
          return (
            <g key={slug}>
              {points.length > 1 && (
                <polyline
                  fill="none"
                  stroke={stroke}
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  points={polylinePoints}
                />
              )}
              {points.map((p, idx) => {
                const isMin = p.price === chartData.minPrice;
                return (
                  <g key={idx}>
                    {isMin && (
                      <circle
                        cx={p.x}
                        cy={p.y}
                        r="8"
                        fill="#10B981"
                        fillOpacity="0.2"
                      />
                    )}
                    <circle
                      cx={p.x}
                      cy={p.y}
                      r={isMin ? "5" : "4"}
                      fill={isMin ? "#059669" : "#FFFFFF"}
                      stroke={isMin ? "#059669" : stroke}
                      strokeWidth="2.5"
                    >
                      <title>{`${p.platformName}: ₹${p.price}${isMin ? " (Lowest)" : ""} (${p.fullDate})`}</title>
                    </circle>
                    {isMin && (
                      <text
                        x={p.x}
                        y={p.y - 10}
                        textAnchor="middle"
                        fontSize="10"
                        fontWeight="700"
                        fill="#047857"
                      >
                        Min ₹{p.price}
                      </text>
                    )}
                  </g>
                );
              })}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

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

  const minHistoryPrice = useMemo(() => {
    if (!history || history.length === 0) return null;
    const available = history.filter((r) => r.is_available).map((r) => Number(r.price));
    const pool = available.length > 0 ? available : history.map((r) => Number(r.price));
    return Math.min(...pool);
  }, [history]);

  if (!product) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="history-modal-title"
    >
      <div className="max-h-[88vh] w-full max-w-xl overflow-hidden rounded-2xl bg-white shadow-xl">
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

        <div className="max-h-[70vh] overflow-y-auto p-5">
          {loading && <p className="text-sm text-slate-500">Loading historical snapshots...</p>}
          {error && <p className="text-sm text-rose-600">{error}</p>}
          {!loading && !error && history.length === 0 && (
            <p className="text-sm text-slate-500">No historical price snapshots recorded yet.</p>
          )}

          {!loading && !error && history.length > 0 && (
            <>
              <PriceTrendChart history={history} />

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
                  {history.map((row, idx) => {
                    const isLowest =
                      row.is_available && Number(row.price) === minHistoryPrice;
                    return (
                      <tr
                        key={`${row.platform_slug}-${row.recorded_at}-${idx}`}
                        className={isLowest ? "bg-emerald-50/70" : ""}
                      >
                        <td className="py-2.5 font-medium text-slate-900">{row.platform_name}</td>
                        <td className="py-2.5 font-semibold text-slate-900">
                          <span className="inline-flex items-center gap-1.5">
                            ₹{row.price}
                            {isLowest && (
                              <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-800">
                                Lowest
                              </span>
                            )}
                          </span>
                        </td>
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
                    );
                  })}
                </tbody>
              </table>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
