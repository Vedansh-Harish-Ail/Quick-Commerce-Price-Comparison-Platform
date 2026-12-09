import { Award, Clock, History, Tag } from "lucide-react";

const PLATFORM_BADGES = {
  blinkit: "bg-amber-300 text-slate-950 border-amber-400",
  zepto: "bg-purple-700 text-white border-purple-800",
};

function formatCurrency(value) {
  if (value === null || value === undefined) return "—";
  return `₹${Number(value).toFixed(0)}`;
}

export default function ProductCard({ product, onOpenHistory }) {
  const { comparison } = product;

  return (
    <article className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition-shadow hover:shadow-md">
      <div>
        {/* Product Header */}
        <div className="flex gap-4">
          <img
            src={product.image_url || "/images/amul-milk.svg"}
            alt={product.name}
            className="h-24 w-24 shrink-0 rounded-xl border border-slate-100 bg-slate-50 object-contain p-1.5"
          />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
                {product.brand_name}
              </span>
              <span className="rounded-md bg-blue-50 px-2 py-0.5 text-xs font-medium text-blue-700">
                {product.pack_size}
              </span>
              <span className="text-xs text-slate-500">{product.category}</span>
            </div>
            <h2 className="mt-1.5 text-base font-bold text-slate-900 sm:text-lg">
              {product.name}
            </h2>
            {product.description && (
              <p className="mt-1 line-clamp-2 text-xs text-slate-600">{product.description}</p>
            )}
          </div>
        </div>

        {/* Lowest Price Banner */}
        <div className="mt-4">
          {comparison.lowest_price !== null ? (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-sm">
              <div className="flex items-center gap-2 font-semibold text-emerald-900">
                <Award className="h-4 w-4 text-emerald-600" />
                {comparison.is_tie ? (
                  <span>
                    Equal Best Price: {formatCurrency(comparison.lowest_price)} on{" "}
                    {comparison.lowest_price_platforms.join(" & ")}
                  </span>
                ) : (
                  <span>
                    Lowest Price: {formatCurrency(comparison.lowest_price)} on{" "}
                    {comparison.lowest_price_platforms[0]}
                  </span>
                )}
              </div>
              {comparison.price_difference > 0 && (
                <span className="rounded-full bg-emerald-600 px-2.5 py-0.5 text-xs font-semibold text-white">
                  Save {formatCurrency(comparison.price_difference)}
                </span>
              )}
            </div>
          ) : (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm font-medium text-rose-800">
              Currently out of stock across selected platforms
            </div>
          )}
        </div>

        {/* Platform Price Comparison Rows */}
        <div className="mt-4 space-y-2.5">
          {product.prices.map((item) => {
            const badgeStyle =
              PLATFORM_BADGES[item.platform_slug] || "bg-slate-800 text-white border-slate-900";

            return (
              <div
                key={item.platform_slug}
                className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border px-3.5 py-3 ${
                  item.is_lowest_price
                    ? "border-emerald-400 bg-emerald-50/40"
                    : "border-slate-200 bg-slate-50/60"
                }`}
              >
                <div className="flex items-center gap-2.5">
                  <span
                    className={`inline-flex items-center rounded-lg border px-2.5 py-1 text-xs font-bold tracking-wide ${badgeStyle}`}
                  >
                    {item.platform_name}
                  </span>
                  {item.is_lowest_price && (
                    <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-semibold text-emerald-800">
                      Cheapest
                    </span>
                  )}
                  <span
                    className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                      item.is_available
                        ? "bg-slate-200/80 text-slate-700"
                        : "bg-rose-100 text-rose-700"
                    }`}
                  >
                    {item.is_available ? "In Stock" : "Out of Stock"}
                  </span>
                </div>

                <div className="flex items-center gap-3 text-right">
                  {item.discount_percent !== null && (
                    <span className="inline-flex items-center gap-1 rounded-md bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-800">
                      <Tag className="h-3 w-3" />
                      {item.discount_percent}% OFF
                    </span>
                  )}
                  <div>
                    <div className="flex items-baseline justify-end gap-1.5">
                      <span className="text-lg font-bold text-slate-900">
                        {formatCurrency(item.current_price)}
                      </span>
                      {item.original_price && item.original_price > item.current_price && (
                        <span className="text-xs text-slate-400 line-through">
                          {formatCurrency(item.original_price)}
                        </span>
                      )}
                    </div>
                    <div className="flex items-center justify-end gap-1 text-[11px] text-slate-500">
                      <Clock className="h-3 w-3" />
                      <span>{item.freshness_label}</span>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Card Footer */}
      <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
        <span className="text-[11px] font-medium text-slate-400">
          Mock / Sample Assessment Data
        </span>
        <button
          type="button"
          onClick={() => onOpenHistory(product)}
          className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
        >
          <History className="h-3.5 w-3.5" />
          Price History
        </button>
      </div>
    </article>
  );
}
