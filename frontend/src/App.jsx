import { useCallback, useEffect, useState } from "react";
import { AlertCircle, Info, RefreshCw, ShoppingBag } from "lucide-react";
import { fetchPlatforms, fetchProducts, triggerProviderRefresh } from "./api/client";
import PriceHistoryModal from "./components/PriceHistoryModal";
import ProductCard from "./components/ProductCard";
import SearchFilterBar from "./components/SearchFilterBar";

export default function App() {
  const [searchInput, setSearchInput] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [platform, setPlatform] = useState("");
  const [availableOnly, setAvailableOnly] = useState(false);
  const [sort, setSort] = useState("price_asc");

  const [platforms, setPlatforms] = useState([]);
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshing, setRefreshing] = useState(false);
  const [refreshNotice, setRefreshNotice] = useState("");
  const [historyProduct, setHistoryProduct] = useState(null);

  // Debounce search input to avoid firing an API call on every single keystroke
  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(searchInput), 250);
    return () => clearTimeout(timer);
  }, [searchInput]);

  useEffect(() => {
    fetchPlatforms()
      .then(setPlatforms)
      .catch(() => setPlatforms([]));
  }, []);

  const loadProducts = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await fetchProducts({
        q: debouncedSearch,
        platform,
        availableOnly,
        sort,
      });
      setProducts(data.items || []);
    } catch (err) {
      setError(err.message || "Could not load products from the backend.");
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch, platform, availableOnly, sort]);

  useEffect(() => {
    loadProducts();
  }, [loadProducts]);

  async function handleRefreshProviders() {
    setRefreshing(true);
    setRefreshNotice("");
    try {
      const res = await triggerProviderRefresh();
      setRefreshNotice(
        `Refreshed ${res.records_processed} price records from ${res.refreshed_platforms.join(", ")}.`
      );
      await loadProducts();
    } catch (err) {
      setError(err.message || "Provider refresh failed.");
    } finally {
      setRefreshing(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-600 text-white">
              <ShoppingBag className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight text-slate-900">
                QuickCompare
              </h1>
              <p className="text-xs text-slate-500">
                Compare grocery prices across Blinkit &amp; Zepto
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleRefreshProviders}
            disabled={refreshing}
            className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60"
          >
            <RefreshCw className={`h-4 w-4 ${refreshing ? "animate-spin" : ""}`} />
            {refreshing ? "Refreshing..." : "Refresh Mock Providers"}
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
        {/* Honest Mock Data Banner */}
        <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900 sm:text-sm">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
          <p>
            <strong>Assessment Demo Notice:</strong> Prices shown below are{" "}
            <strong>mock/sample assessment data</strong> (not live Blinkit or Zepto prices),
            ingested through pluggable JSON &amp; HTML provider adapters.
          </p>
        </div>

        {refreshNotice && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm font-medium text-emerald-800">
            {refreshNotice}
          </div>
        )}

        <SearchFilterBar
          searchInput={searchInput}
          onSearchChange={setSearchInput}
          platform={platform}
          onPlatformChange={setPlatform}
          platforms={platforms}
          availableOnly={availableOnly}
          onAvailableOnlyChange={setAvailableOnly}
          sort={sort}
          onSortChange={setSort}
        />

        {/* Results Count */}
        {!loading && !error && (
          <div className="flex items-center justify-between text-sm text-slate-600">
            <span>
              Showing <strong>{products.length}</strong>{" "}
              {products.length === 1 ? "product" : "products"}
              {debouncedSearch ? ` for "${debouncedSearch}"` : ""}
            </span>
          </div>
        )}

        {/* Loading State */}
        {loading && (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            {[1, 2, 3, 4].map((n) => (
              <div
                key={n}
                className="h-64 animate-pulse rounded-2xl border border-slate-200 bg-white p-5"
              >
                <div className="flex gap-4">
                  <div className="h-24 w-24 rounded-xl bg-slate-200" />
                  <div className="flex-1 space-y-3">
                    <div className="h-4 w-1/3 rounded bg-slate-200" />
                    <div className="h-5 w-2/3 rounded bg-slate-200" />
                  </div>
                </div>
                <div className="mt-6 h-10 rounded-xl bg-slate-200" />
                <div className="mt-3 h-14 rounded-xl bg-slate-100" />
              </div>
            ))}
          </div>
        )}

        {/* Error State */}
        {!loading && error && (
          <div className="flex flex-col items-center justify-center rounded-2xl border border-rose-200 bg-white p-8 text-center">
            <AlertCircle className="h-8 w-8 text-rose-500" />
            <h2 className="mt-2 text-base font-semibold text-slate-900">Unable to load products</h2>
            <p className="mt-1 text-sm text-slate-600">{error}</p>
            <button
              type="button"
              onClick={loadProducts}
              className="mt-4 rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800"
            >
              Try Again
            </button>
          </div>
        )}

        {/* Empty / No Results State */}
        {!loading && !error && products.length === 0 && (
          <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center">
            <p className="text-base font-semibold text-slate-900">No matching products found</p>
            <p className="mt-1 text-sm text-slate-500">
              Try searching for Amul Milk, Tata Salt, Aashirvaad Atta, Fortune Oil, or Maggi.
            </p>
            <button
              type="button"
              onClick={() => {
                setSearchInput("");
                setPlatform("");
                setAvailableOnly(false);
              }}
              className="mt-4 rounded-xl border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Reset Filters
            </button>
          </div>
        )}

        {/* Product Grid */}
        {!loading && !error && products.length > 0 && (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            {products.map((product) => (
              <ProductCard
                key={product.id}
                product={product}
                onOpenHistory={setHistoryProduct}
              />
            ))}
          </div>
        )}
      </main>

      <PriceHistoryModal
        product={historyProduct}
        onClose={() => setHistoryProduct(null)}
      />
    </div>
  );
}
