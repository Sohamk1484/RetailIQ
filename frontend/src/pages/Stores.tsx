
import { useCallback, useEffect, useMemo, useState } from "react";

import {
    Activity,
    Database,
    MapPin,
    RefreshCw,
    Search,
    Store,
    TrendingUp,
} from "lucide-react";

interface HistoricalStore {
    store_nbr: number;
    city: string;
    state: string;
    type: string;
    cluster: number;
    total_sales: number;
}

interface ForecastStore {
    store_nbr: number;
    predicted_sales: number;
}

interface HistoricalStoresResponse {
    count: number;
    stores: HistoricalStore[];
}

interface ForecastStoresResponse {
    count: number;
    stores: ForecastStore[];
}

interface StoreInsight extends HistoricalStore {
    predicted_sales: number;
}

const API =
    import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function fetchJSON<T>(path: string): Promise<T> {
    const response = await fetch(`${API}${path}`);

    if (!response.ok) {
        throw new Error(`API request failed: ${path} (${response.status})`);
    }

    return response.json() as Promise<T>;
}

const formatNumber = (value: number) =>
    new Intl.NumberFormat("en-US", {
        maximumFractionDigits: 0,
    }).format(value);

const compact = (value: number) =>
    new Intl.NumberFormat("en-US", {
        notation: "compact",
        maximumFractionDigits: 2,
    }).format(value);

function LoadingState() {
    return (
        <div className="stores-state">
            <div className="stores-spinner" />
            <h2>Loading store intelligence</h2>
            <p>Retrieving historical and forecast store data...</p>
        </div>
    );
}

export default function Stores() {
    const [stores, setStores] = useState<StoreInsight[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [search, setSearch] = useState("");

    const loadStores = useCallback(async () => {
        try {
            setLoading(true);
            setError("");

            const [historicalResponse, forecastResponse] =
                await Promise.all([
                    fetchJSON<HistoricalStoresResponse>(
                        "/api/v1/analytics/historical/stores?limit=54"
                    ),
                    fetchJSON<ForecastStoresResponse>(
                        "/api/v1/analytics/stores"
                    ),
                ]);

            const forecastByStore = new Map(
                forecastResponse.stores.map((store) => [
                    store.store_nbr,
                    store.predicted_sales,
                ])
            );

            const combinedStores = historicalResponse.stores.map(
                (store) => ({
                    ...store,
                    predicted_sales:
                        forecastByStore.get(store.store_nbr) ?? 0,
                })
            );

            setStores(combinedStores);
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Unable to load store analytics."
            );
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        void loadStores();
    }, [loadStores]);

    const filteredStores = useMemo(() => {
        const query = search.trim().toLowerCase();

        return [...stores]
            .filter((store) => {
                if (!query) return true;

                return [
                    String(store.store_nbr),
                    store.city,
                    store.state,
                    store.type,
                    String(store.cluster),
                ].some((value) => value.toLowerCase().includes(query));
            })
            .sort((a, b) => b.total_sales - a.total_sales);
    }, [stores, search]);

    const metrics = useMemo(() => {
        const historicalTotal = stores.reduce(
            (total, store) => total + store.total_sales,
            0
        );

        const forecastTotal = stores.reduce(
            (total, store) => total + store.predicted_sales,
            0
        );

        return {
            storeCount: stores.length,
            historicalTotal,
            forecastTotal,
            averageSales:
                stores.length > 0
                    ? historicalTotal / stores.length
                    : 0,
        };
    }, [stores]);

    if (loading) {
        return <LoadingState />;
    }

    if (error) {
        return (
            <div className="stores-state stores-error">
                <Activity size={32} />
                <h2>Unable to load store insights</h2>
                <p>{error}</p>

                <button
                    className="stores-retry"
                    onClick={() => void loadStores()}
                >
                    <RefreshCw size={16} />
                    Retry connection
                </button>
            </div>
        );
    }

    return (
        <div className="stores-page">
            <section className="stores-welcome">
                <div>
                    <div className="stores-eyebrow">
                        <span />
                        RETAIL NETWORK INTELLIGENCE
                    </div>

                    <h2>Store insights</h2>

                    <p>
                        Explore store-level performance, compare historical
                        sales with predicted demand, and understand your
                        retail network.
                    </p>
                </div>

                <div className="stores-network-badge">
                    <Store size={18} />
                    <span>{metrics.storeCount} stores analysed</span>
                </div>
            </section>

            <section className="stores-kpi-grid">
                <article className="stores-kpi-card">
                    <div className="stores-kpi-heading">
                        <span>Total stores</span>
                        <div>
                            <Store size={19} />
                        </div>
                    </div>

                    <strong>{formatNumber(metrics.storeCount)}</strong>
                    <small>Stores in historical dataset</small>
                </article>

                <article className="stores-kpi-card">
                    <div className="stores-kpi-heading">
                        <span>Historical sales</span>
                        <div>
                            <Database size={19} />
                        </div>
                    </div>

                    <strong>{compact(metrics.historicalTotal)}</strong>
                    <small>Total recorded sales volume</small>
                </article>

                <article className="stores-kpi-card">
                    <div className="stores-kpi-heading">
                        <span>Predicted sales</span>
                        <div>
                            <TrendingUp size={19} />
                        </div>
                    </div>

                    <strong>{compact(metrics.forecastTotal)}</strong>
                    <small>Forecast volume across stores</small>
                </article>

                <article className="stores-kpi-card">
                    <div className="stores-kpi-heading">
                        <span>Average per store</span>
                        <div>
                            <Activity size={19} />
                        </div>
                    </div>

                    <strong>{compact(metrics.averageSales)}</strong>
                    <small>Historical average sales volume</small>
                </article>
            </section>

            <section className="stores-section">
                <div className="stores-section-heading">
                    <div>
                        <h3>Store performance ranking</h3>
                        <p>
                            Stores ranked by total historical sales volume.
                        </p>
                    </div>

                    <span className="stores-section-tag">
                        HISTORICAL PERFORMANCE
                    </span>
                </div>

                <article className="stores-panel">
                    <div className="stores-toolbar">
                        <div>
                            <h4>All retail stores</h4>
                            <p>
                                {filteredStores.length} of {stores.length} stores
                            </p>
                        </div>

                        <div className="stores-search">
                            <Search size={17} />

                            <input
                                type="text"
                                placeholder="Search store, city or state..."
                                value={search}
                                onChange={(event) =>
                                    setSearch(event.target.value)
                                }
                                aria-label="Search stores"
                            />
                        </div>
                    </div>

                    {filteredStores.length === 0 ? (
                        <div className="stores-empty">
                            <Search size={25} />
                            <strong>No matching stores</strong>
                            <span>
                                Try another store number, city or state.
                            </span>
                        </div>
                    ) : (
                        <div className="stores-table-wrapper">
                            <table className="stores-table">
                                <thead>
                                    <tr>
                                        <th>Rank</th>
                                        <th>Store</th>
                                        <th>Location</th>
                                        <th>Type</th>
                                        <th>Cluster</th>
                                        <th>Historical sales</th>
                                        <th>Predicted sales</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    {filteredStores.map((store, index) => (
                                        <tr key={store.store_nbr}>
                                            <td>
                                                <span className="stores-rank">
                                                    {String(index + 1).padStart(
                                                        2,
                                                        "0"
                                                    )}
                                                </span>
                                            </td>

                                            <td>
                                                <div className="stores-name">
                                                    <div>
                                                        <Store size={17} />
                                                    </div>
                                                    <strong>
                                                        Store {store.store_nbr}
                                                    </strong>
                                                </div>
                                            </td>

                                            <td>
                                                <div className="stores-location">
                                                    <MapPin size={15} />
                                                    <span>
                                                        {store.city}, {store.state}
                                                    </span>
                                                </div>
                                            </td>

                                            <td>
                                                <span className="stores-type">
                                                    {store.type}
                                                </span>
                                            </td>

                                            <td>
                                                <span className="stores-cluster">
                                                    {store.cluster}
                                                </span>
                                            </td>

                                            <td>
                                                <strong className="stores-sales">
                                                    {compact(store.total_sales)}
                                                </strong>
                                            </td>

                                            <td>
                                                <strong className="stores-prediction">
                                                    {compact(store.predicted_sales)}
                                                </strong>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}

                    <div className="stores-table-footer">
                        <div>
                            <Database size={15} />
                            <span>
                                Historical and forecast analytics
                            </span>
                        </div>

                        <span>Sorted by historical sales</span>
                    </div>
                </article>
            </section>

            <section className="stores-insight-note">
                <div>
                    <TrendingUp size={20} />
                </div>

                <p>
                    <strong>Performance methodology</strong>
                    Historical rankings use aggregated sales records from the
                    analytics database. Predicted sales use the separate
                    store-level forecast endpoint. Both values represent sales
                    volume, not monetary revenue.
                </p>
            </section>
        </div>
    );
}
