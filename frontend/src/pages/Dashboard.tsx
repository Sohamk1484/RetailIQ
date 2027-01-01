
import { useEffect, useState } from "react";

import {
    Activity,
    BarChart3,
    CalendarDays,
    Database,
    RefreshCw,
    Store,
    Tags,
    TrendingUp,
} from "lucide-react";

interface Metadata {
    dataset: {
        records: number;
        stores: number;
        product_families: number;
        forecast_days: number;
        start_date: string;
        end_date: string;
    };
    forecasting: {
        model: string;
        validation_mae: number;
        validation_rmse: number;
        validation_wape_percent: number;
        holdout_mae: number;
        holdout_rmse: number;
        holdout_wape_percent: number;
    };
}

interface HistoricalOverview {
    total_historical_sales: number;
    average_daily_sales: number;
    observed_days: number;
    start_date: string;
    end_date: string;
    store_count: number;
    product_family_count: number;
}

interface Trend {
    period: string;
    total_sales: number;
}

interface StoreData {
    store_nbr: number;
    city: string;
    state: string;
    total_sales: number;
}

interface Family {
    family: string;
    total_sales: number;
    promotion_items: number;
}

interface ForecastOverview {
    total_predicted_sales: number;
    average_daily_sales: number;
    forecast_days: number;
    daily_sales: {
        date: string;
        predicted_sales: number;
    }[];
}

interface DashboardData {
    metadata: Metadata;
    historical: HistoricalOverview;
    trends: Trend[];
    stores: StoreData[];
    families: Family[];
    forecast: ForecastOverview;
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

function formatDate(value: string) {
    return new Date(`${value}T00:00:00`).toLocaleDateString("en-GB", {
        day: "2-digit",
        month: "short",
        year: "numeric",
    });
}

function SalesChart({ data }: { data: Trend[] }) {
    if (!data.length) {
        return <div className="dashboard-empty">No trend data available.</div>;
    }

    const width = 760;
    const height = 260;
    const padding = { top: 20, right: 15, bottom: 35, left: 15 };

    const values = data.map((item) => item.total_sales);
    const min = Math.min(...values);
    const max = Math.max(...values);
    const range = max - min || 1;

    const coordinates = values.map((value, index) => {
        const x =
            padding.left +
            (index / Math.max(values.length - 1, 1)) *
            (width - padding.left - padding.right);

        const y =
            height -
            padding.bottom -
            ((value - min) / range) *
            (height - padding.top - padding.bottom);

        return { x, y };
    });

    const linePoints = coordinates
        .map((point) => `${point.x},${point.y}`)
        .join(" ");

    const areaPoints = [
        `${coordinates[0].x},${height - padding.bottom}`,
        ...coordinates.map((point) => `${point.x},${point.y}`),
        `${coordinates[coordinates.length - 1].x},${height - padding.bottom}`,
    ].join(" ");

    const labels = [
        data[0].period,
        data[Math.floor(data.length / 2)].period,
        data[data.length - 1].period,
    ];

    return (
        <div className="dashboard-chart">
            <svg
                viewBox={`0 0 ${width} ${height}`}
                role="img"
                aria-label="Monthly historical sales trend"
            >
                <defs>
                    <linearGradient
                        id="salesAreaGradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                    >
                        <stop offset="0%" stopColor="#397cf6" stopOpacity="0.22" />
                        <stop offset="100%" stopColor="#397cf6" stopOpacity="0.01" />
                    </linearGradient>
                </defs>

                {[0, 1, 2, 3].map((line) => {
                    const y =
                        padding.top +
                        line *
                        ((height - padding.top - padding.bottom) / 3);

                    return (
                        <line
                            key={line}
                            x1={padding.left}
                            y1={y}
                            x2={width - padding.right}
                            y2={y}
                            className="dashboard-chart-grid"
                        />
                    );
                })}

                <polygon points={areaPoints} fill="url(#salesAreaGradient)" />

                <polyline
                    points={linePoints}
                    fill="none"
                    stroke="#397cf6"
                    strokeWidth="3"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                />

                {coordinates.map((point, index) => (
                    <circle
                        key={index}
                        cx={point.x}
                        cy={point.y}
                        r="2.5"
                        fill="#397cf6"
                    />
                ))}
            </svg>

            <div className="dashboard-chart-labels">
                {labels.map((label, index) => (
                    <span key={`${label}-${index}`}>{label}</span>
                ))}
            </div>
        </div>
    );
}

function RankingBars({ items }: { items: Family[] }) {
    if (!items.length) {
        return (
            <div className="dashboard-empty">
                No product family data available.
            </div>
        );
    }

    const maximum = Math.max(
        ...items.map((item) => item.total_sales),
        1
    );

    return (
        <div className="dashboard-ranking-bars">
            {items.map((item, index) => (
                <div className="dashboard-bar-item" key={item.family}>
                    <div className="dashboard-bar-heading">
                        <span>
                            <span className="dashboard-bar-rank">
                                {index + 1}
                            </span>
                            {item.family}
                        </span>

                        <strong>{compact(item.total_sales)}</strong>
                    </div>

                    <div className="dashboard-bar-track">
                        <div
                            className="dashboard-bar-fill"
                            style={{
                                width: `${(item.total_sales / maximum) * 100}%`,
                            }}
                        />
                    </div>
                </div>
            ))}
        </div>
    );
}

function LoadingState() {
    return (
        <div className="dashboard-state">
            <div className="dashboard-spinner" />
            <h2>Loading your analytics</h2>
            <p>Connecting to RetailIQ data services...</p>
        </div>
    );
}

export default function Dashboard() {
    const [data, setData] = useState<DashboardData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    async function loadDashboard() {
        try {
            setLoading(true);
            setError("");

            const [
                metadata,
                historical,
                trendsResponse,
                storesResponse,
                familiesResponse,
                forecast,
            ] = await Promise.all([
                fetchJSON<Metadata>("/api/v1/metadata"),
                fetchJSON<HistoricalOverview>(
                    "/api/v1/analytics/historical/overview"
                ),
                fetchJSON<{ trends: Trend[] }>(
                    "/api/v1/analytics/historical/trends?granularity=monthly"
                ),
                fetchJSON<{ stores: StoreData[] }>(
                    "/api/v1/analytics/historical/stores?limit=5"
                ),
                fetchJSON<{ families: Family[] }>(
                    "/api/v1/analytics/historical/families?limit=5"
                ),
                fetchJSON<ForecastOverview>("/api/v1/analytics/overview"),
            ]);

            setData({
                metadata,
                historical,
                trends: trendsResponse.trends,
                stores: storesResponse.stores,
                families: familiesResponse.families,
                forecast,
            });
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Unable to load dashboard."
            );
        } finally {
            setLoading(false);
        }
    }

    useEffect(() => {
        void loadDashboard();
    }, []);

    if (loading) {
        return <LoadingState />;
    }

    if (error || !data) {
        return (
            <div className="dashboard-state dashboard-error">
                <Activity size={32} />
                <h2>Unable to load analytics</h2>
                <p>{error || "No dashboard data was returned."}</p>

                <button
                    className="dashboard-retry"
                    onClick={loadDashboard}
                >
                    <RefreshCw size={16} />
                    Retry connection
                </button>
            </div>
        );
    }

    const {
        metadata,
        historical,
        trends,
        stores,
        families,
        forecast,
    } = data;

    const kpis = [
        {
            label: "Total historical sales",
            value: compact(historical.total_historical_sales),
            description: "Total recorded sales volume",
            icon: BarChart3,
        },
        {
            label: "Average daily sales",
            value: compact(historical.average_daily_sales),
            description: "Average units sold per day",
            icon: TrendingUp,
        },
        {
            label: "Retail stores",
            value: formatNumber(historical.store_count),
            description: "Stores in historical dataset",
            icon: Store,
        },
        {
            label: "Product families",
            value: formatNumber(historical.product_family_count),
            description: "Distinct product categories",
            icon: Tags,
        },
    ];

    return (
        <div className="dashboard-page">
            <section className="dashboard-welcome">
                <div>
                    <div className="dashboard-section-eyebrow">
                        <span className="dashboard-eyebrow-dot" />
                        BUSINESS PERFORMANCE
                    </div>

                    <h2>Executive overview</h2>

                    <p>
                        Your retail performance, historical trends and predictive
                        intelligence in one place.
                    </p>
                </div>

                <div className="dashboard-date-range">
                    <CalendarDays size={17} />
                    <span>
                        {formatDate(historical.start_date)} —{" "}
                        {formatDate(historical.end_date)}
                    </span>
                </div>
            </section>

            <section className="dashboard-kpi-grid">
                {kpis.map((kpi) => {
                    const Icon = kpi.icon;

                    return (
                        <article
                            className="dashboard-kpi-card"
                            key={kpi.label}
                        >
                            <div className="dashboard-kpi-top">
                                <span>{kpi.label}</span>

                                <div className="dashboard-kpi-icon">
                                    <Icon size={19} />
                                </div>
                            </div>

                            <strong className="dashboard-kpi-value">
                                {kpi.value}
                            </strong>

                            <span className="dashboard-kpi-description">
                                {kpi.description}
                            </span>
                        </article>
                    );
                })}
            </section>

            <section className="dashboard-section">
                <div className="dashboard-section-heading">
                    <div>
                        <h3>Historical sales performance</h3>
                        <p>
                            Monthly sales volume across the observed period.
                        </p>
                    </div>

                    <span className="dashboard-section-tag">
                        HISTORICAL DATA
                    </span>
                </div>

                <article className="dashboard-panel">
                    <div className="dashboard-panel-heading">
                        <div>
                            <h4>Sales trend</h4>
                            <p>
                                {trends.length} monthly reporting periods
                            </p>
                        </div>

                        <span className="dashboard-unit-label">
                            UNITS SOLD
                        </span>
                    </div>

                    <SalesChart data={trends} />
                </article>
            </section>

            <section className="dashboard-ranking-grid">
                <article className="dashboard-panel">
                    <div className="dashboard-panel-heading">
                        <div>
                            <h4>Top performing stores</h4>
                            <p>
                                Ranked by historical sales volume
                            </p>
                        </div>

                        <Store
                            size={19}
                            className="dashboard-muted-icon"
                        />
                    </div>

                    <div className="dashboard-store-list">
                        {stores.map((store, index) => (
                            <div
                                className="dashboard-store-row"
                                key={store.store_nbr}
                            >
                                <span className="dashboard-store-rank">
                                    {String(index + 1).padStart(2, "0")}
                                </span>

                                <div className="dashboard-store-info">
                                    <strong>
                                        Store {store.store_nbr}
                                    </strong>

                                    <span>
                                        {store.city}, {store.state}
                                    </span>
                                </div>

                                <strong className="dashboard-store-sales">
                                    {compact(store.total_sales)}
                                </strong>
                            </div>
                        ))}
                    </div>
                </article>

                <article className="dashboard-panel">
                    <div className="dashboard-panel-heading">
                        <div>
                            <h4>Top product families</h4>
                            <p>
                                Categories ranked by historical sales
                            </p>
                        </div>

                        <Database
                            size={19}
                            className="dashboard-muted-icon"
                        />
                    </div>

                    <RankingBars items={families} />
                </article>
            </section>

            <section className="dashboard-section">
                <div className="dashboard-section-heading">
                    <div>
                        <h3>Demand forecast overview</h3>
                        <p>
                            Machine-learning predictions for the upcoming
                            forecast period.
                        </p>
                    </div>

                    <span className="dashboard-section-tag dashboard-forecast-tag">
                        LIGHTGBM
                    </span>
                </div>

                <div className="dashboard-forecast-grid">
                    <article className="dashboard-forecast-card">
                        <div className="dashboard-forecast-icon">
                            <TrendingUp size={20} />
                        </div>

                        <span>Total predicted sales</span>
                        <strong>
                            {compact(forecast.total_predicted_sales)}
                        </strong>

                        <small>
                            Forecast volume over {forecast.forecast_days} days
                        </small>
                    </article>

                    <article className="dashboard-forecast-card">
                        <div className="dashboard-forecast-icon">
                            <Activity size={20} />
                        </div>

                        <span>Average daily forecast</span>
                        <strong>
                            {compact(forecast.average_daily_sales)}
                        </strong>

                        <small>Predicted units per day</small>
                    </article>

                    <article className="dashboard-forecast-card">
                        <div className="dashboard-forecast-icon">
                            <CalendarDays size={20} />
                        </div>

                        <span>Forecast horizon</span>
                        <strong>{forecast.forecast_days} days</strong>

                        <small>Daily demand predictions</small>
                    </article>
                </div>
            </section>

            <section className="dashboard-section">
                <div className="dashboard-section-heading">
                    <div>
                        <h3>Forecast model evaluation</h3>
                        <p>
                            Validation and independent holdout performance.
                        </p>
                    </div>

                    <span className="dashboard-section-tag">
                        MODEL PERFORMANCE
                    </span>
                </div>

                <article className="dashboard-panel">
                    <div className="dashboard-model-heading">
                        <div>
                            <h4>{metadata.forecasting.model}</h4>
                            <p>
                                Recursive multi-step forecasting architecture
                            </p>
                        </div>

                        <span className="dashboard-model-status">
                            <span />
                            EVALUATED
                        </span>
                    </div>

                    <div className="dashboard-model-metrics">
                        <div>
                            <span>Validation MAE</span>
                            <strong>
                                {metadata.forecasting.validation_mae.toFixed(3)}
                            </strong>
                            <small>Mean absolute error</small>
                        </div>

                        <div>
                            <span>Validation RMSE</span>
                            <strong>
                                {metadata.forecasting.validation_rmse.toFixed(3)}
                            </strong>
                            <small>Root mean squared error</small>
                        </div>

                        <div>
                            <span>Validation WAPE</span>
                            <strong>
                                {metadata.forecasting.validation_wape_percent.toFixed(2)}%
                            </strong>
                            <small>Weighted absolute percentage error</small>
                        </div>

                        <div>
                            <span>Holdout MAE</span>
                            <strong>
                                {metadata.forecasting.holdout_mae.toFixed(3)}
                            </strong>
                            <small>Independent evaluation</small>
                        </div>

                        <div>
                            <span>Holdout RMSE</span>
                            <strong>
                                {metadata.forecasting.holdout_rmse.toFixed(3)}
                            </strong>
                            <small>Independent evaluation</small>
                        </div>

                        <div>
                            <span>Holdout WAPE</span>
                            <strong>
                                {metadata.forecasting.holdout_wape_percent.toFixed(2)}%
                            </strong>
                            <small>Independent evaluation</small>
                        </div>
                    </div>
                </article>
            </section>

            <div className="dashboard-data-footer">
                <div>
                    <Database size={16} />
                    <span>
                        {formatNumber(metadata.dataset.records)} forecast records
                    </span>
                </div>

                <span>{metadata.dataset.stores} stores</span>
                <span>
                    {metadata.dataset.product_families} product families
                </span>
            </div>
        </div>
    );
}
