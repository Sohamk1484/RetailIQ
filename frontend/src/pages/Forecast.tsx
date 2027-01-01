
import { useCallback, useEffect, useState } from "react";
import {
    Activity,
    CalendarDays,
    ChevronDown,
    RefreshCw,
    SlidersHorizontal,
    Sparkles,
    Store,
    TrendingUp,
} from "lucide-react";

const API =
    import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

interface Metadata {
    dataset: {
        stores: number;
        product_families: number;
        forecast_days: number;
    };
    forecasting: {
        model: string;
        holdout_wape_percent: number;
        holdout_mae: number;
    };
    available_stores: number[];
    available_families: string[];
}

interface ForecastRecord {
    id: number;
    date: string;
    store_nbr: number;
    family: string;
    predicted_sales: number;
}

interface ForecastResponse {
    filters: {
        store_nbr: number | null;
        family: string | null;
        horizon_days: number;
    };
    count: number;
    forecasts: ForecastRecord[];
}

interface ForecastPoint {
    date: string;
    predicted_sales: number;
}

const compact = (value: number) =>
    new Intl.NumberFormat("en-US", {
        notation: "compact",
        maximumFractionDigits: 2,
    }).format(value);

const number = (value: number) =>
    new Intl.NumberFormat("en-US", {
        maximumFractionDigits: 0,
    }).format(value);

function ForecastChart({ data }: { data: ForecastPoint[] }) {
    if (!data.length) {
        return (
            <div className="forecast-empty">
                No forecast data available for these filters.
            </div>
        );
    }

    const width = 760;
    const height = 270;
    const padding = 28;

    const values = data.map((item) => item.predicted_sales);
    const min = Math.min(...values);
    const max = Math.max(...values);
    const range = max - min || 1;

    const coordinates = values.map((value, index) => {
        const x =
            padding +
            (index / Math.max(values.length - 1, 1)) *
            (width - padding * 2);

        const y =
            height -
            padding -
            ((value - min) / range) * (height - padding * 2);

        return { x, y };
    });

    const points = coordinates
        .map((point) => `${point.x},${point.y}`)
        .join(" ");

    const areaPoints = [
        `${coordinates[0].x},${height - padding}`,
        ...coordinates.map((point) => `${point.x},${point.y}`),
        `${coordinates[coordinates.length - 1].x},${height - padding}`,
    ].join(" ");

    const labels = [
        data[0].date,
        data[Math.floor(data.length / 2)].date,
        data[data.length - 1].date,
    ];

    return (
        <div className="forecast-chart">
            <svg
                viewBox={`0 0 ${width} ${height}`}
                role="img"
                aria-label="Daily predicted sales forecast"
            >
                <defs>
                    <linearGradient
                        id="forecastGradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                    >
                        <stop
                            offset="0%"
                            stopColor="#16b8cf"
                            stopOpacity=".26"
                        />
                        <stop
                            offset="100%"
                            stopColor="#16b8cf"
                            stopOpacity="0"
                        />
                    </linearGradient>
                </defs>

                {[0, 1, 2, 3].map((line) => {
                    const y =
                        padding +
                        line * ((height - padding * 2) / 3);

                    return (
                        <line
                            key={line}
                            x1={padding}
                            y1={y}
                            x2={width - padding}
                            y2={y}
                            className="forecast-grid-line"
                        />
                    );
                })}

                <polygon
                    points={areaPoints}
                    fill="url(#forecastGradient)"
                />

                <polyline
                    points={points}
                    fill="none"
                    stroke="#16b8cf"
                    strokeWidth="3"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                />

                {coordinates.map((point, index) => (
                    <circle
                        key={index}
                        cx={point.x}
                        cy={point.y}
                        r="3"
                        fill="#16b8cf"
                    />
                ))}
            </svg>

            <div className="forecast-chart-labels">
                {labels.map((label, index) => (
                    <span key={`${label}-${index}`}>
                        {new Date(`${label}T00:00:00`).toLocaleDateString(
                            "en-GB",
                            {
                                day: "2-digit",
                                month: "short",
                            }
                        )}
                    </span>
                ))}
            </div>
        </div>
    );
}

export default function Forecast() {
    const [metadata, setMetadata] = useState<Metadata | null>(null);
    const [store, setStore] = useState("all");
    const [family, setFamily] = useState("all");
    const [horizon, setHorizon] = useState(16);

    const [result, setResult] = useState<ForecastPoint[] | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [initializing, setInitializing] = useState(true);

    useEffect(() => {
        async function loadMetadata() {
            try {
                const response = await fetch(`${API}/api/v1/metadata`);

                if (!response.ok) {
                    throw new Error(
                        `Metadata request failed (${response.status})`
                    );
                }

                const data: Metadata = await response.json();

                setMetadata(data);
                setHorizon(data.dataset.forecast_days);
            } catch (err) {
                setError(
                    err instanceof Error
                        ? err.message
                        : "Unable to load metadata."
                );
            } finally {
                setInitializing(false);
            }
        }

        void loadMetadata();
    }, []);

    const generateForecast = useCallback(async () => {
        try {
            setLoading(true);
            setError("");
            setResult(null);

            const params = new URLSearchParams({
                horizon: String(horizon),
            });

            if (store !== "all") {
                params.set("store_nbr", store);
            }

            if (family !== "all") {
                params.set("family", family);
            }

            const response = await fetch(
                `${API}/api/v1/forecast?${params.toString()}`
            );

            if (!response.ok) {
                const body = await response.text();

                throw new Error(
                    `Forecast request failed (${response.status}): ${body}`
                );
            }

            const data: ForecastResponse = await response.json();

            // Aggregate individual forecast records into daily totals.
            const dailyTotals = new Map<string, number>();

            for (const record of data.forecasts) {
                dailyTotals.set(
                    record.date,
                    (dailyTotals.get(record.date) || 0) +
                    record.predicted_sales
                );
            }

            const dailyResults = Array.from(
                dailyTotals,
                ([date, predicted_sales]) => ({
                    date,
                    predicted_sales,
                })
            ).sort((a, b) => a.date.localeCompare(b.date));

            setResult(dailyResults);
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Unable to generate forecast."
            );
        } finally {
            setLoading(false);
        }
    }, [store, family, horizon]);

    // Generate initially and refresh when a filter changes.
    useEffect(() => {
        if (metadata) {
            void generateForecast();
        }
    }, [metadata, generateForecast]);

    const totalPredictedSales =
        result?.reduce(
            (total, item) => total + item.predicted_sales,
            0
        ) ?? 0;

    const forecastDays = result?.length ?? 0;

    const averageDailySales =
        forecastDays > 0
            ? totalPredictedSales / forecastDays
            : 0;

    if (initializing) {
        return (
            <div className="forecast-state">
                <div className="forecast-spinner" />
                <h2>Preparing forecasting engine</h2>
                <p>Loading model and dataset information...</p>
            </div>
        );
    }

    if (!metadata) {
        return (
            <div className="forecast-state forecast-error">
                <Activity size={30} />
                <h2>Forecasting service unavailable</h2>
                <p>{error || "Unable to connect to the backend."}</p>
            </div>
        );
    }

    return (
        <div className="forecast-page">
            <section className="forecast-hero">
                <div className="forecast-hero-content">
                    <div className="forecast-eyebrow">
                        <Sparkles size={15} />
                        MACHINE LEARNING INTELLIGENCE
                    </div>

                    <h2>
                        Anticipate demand.
                        <br />
                        <span>Plan with confidence.</span>
                    </h2>

                    <p>
                        Generate daily retail sales predictions using the
                        trained {metadata.forecasting.model} forecasting model.
                    </p>

                    <div className="forecast-model-chip">
                        <span />
                        {metadata.forecasting.model} forecasting engine
                    </div>
                </div>

                <div className="forecast-hero-symbol">
                    <TrendingUp size={76} strokeWidth={1.2} />
                    <div className="forecast-symbol-orbit" />
                </div>
            </section>

            <section className="forecast-section">
                <div className="forecast-section-heading">
                    <div>
                        <span className="forecast-section-eyebrow">
                            CONFIGURATION
                        </span>
                        <h3>Build your forecast</h3>
                        <p>Choose the scope and prediction horizon.</p>
                    </div>
                    <SlidersHorizontal size={21} />
                </div>

                <div className="forecast-controls">
                    <label className="forecast-control">
                        <span>Store</span>

                        <div className="forecast-select-wrap">
                            <Store size={17} />

                            <select
                                value={store}
                                onChange={(e) => setStore(e.target.value)}
                            >
                                <option value="all">All stores</option>

                                {metadata.available_stores.map(
                                    (storeNumber) => (
                                        <option
                                            value={storeNumber}
                                            key={storeNumber}
                                        >
                                            Store {storeNumber}
                                        </option>
                                    )
                                )}
                            </select>

                            <ChevronDown size={15} />
                        </div>
                    </label>

                    <label className="forecast-control">
                        <span>Product family</span>

                        <div className="forecast-select-wrap">
                            <Activity size={17} />

                            <select
                                value={family}
                                onChange={(e) => setFamily(e.target.value)}
                            >
                                <option value="all">
                                    All product families
                                </option>

                                {metadata.available_families.map(
                                    (familyName) => (
                                        <option
                                            value={familyName}
                                            key={familyName}
                                        >
                                            {familyName}
                                        </option>
                                    )
                                )}
                            </select>

                            <ChevronDown size={15} />
                        </div>
                    </label>

                    <label className="forecast-control">
                        <span>Forecast horizon</span>

                        <div className="forecast-select-wrap">
                            <CalendarDays size={17} />

                            <select
                                value={horizon}
                                onChange={(e) =>
                                    setHorizon(Number(e.target.value))
                                }
                            >
                                {[7, 14, metadata.dataset.forecast_days]
                                    .filter(
                                        (days, index, options) =>
                                            days <= metadata.dataset.forecast_days &&
                                            options.indexOf(days) === index
                                    )
                                    .sort((a, b) => a - b)
                                    .map((days) => (
                                        <option value={days} key={days}>
                                            {days} days
                                        </option>
                                    ))}
                            </select>

                            <ChevronDown size={15} />
                        </div>
                    </label>

                    <button
                        className="forecast-generate-button"
                        onClick={() => void generateForecast()}
                        disabled={loading}
                    >
                        {loading ? (
                            <RefreshCw
                                size={17}
                                className="forecast-button-spin"
                            />
                        ) : (
                            <Sparkles size={17} />
                        )}

                        {loading ? "Generating..." : "Generate forecast"}
                    </button>
                </div>

                <p className="forecast-control-note">
                    Predictions are generated from the available dataset.
                    The maximum supported forecast horizon is{" "}
                    {metadata.dataset.forecast_days} days.
                </p>
            </section>

            {error && (
                <div className="forecast-error-banner">
                    <Activity size={18} />

                    <div>
                        <strong>Forecast generation failed</strong>
                        <p>{error}</p>
                    </div>
                </div>
            )}

            {result !== null && !loading && (
                <>
                    <section className="forecast-results">
                        <div className="forecast-results-heading">
                            <div>
                                <span className="forecast-section-eyebrow">
                                    MODEL OUTPUT
                                </span>

                                <h3>Forecast results</h3>

                                <p>
                                    {store === "all"
                                        ? "All stores"
                                        : `Store ${store}`}{" "}
                                    ·{" "}
                                    {family === "all"
                                        ? "All product families"
                                        : family}
                                </p>
                            </div>

                            <span className="forecast-result-status">
                                <span />
                                GENERATED
                            </span>
                        </div>

                        <div className="forecast-result-metrics">
                            <article>
                                <span>Total predicted sales</span>
                                <strong>
                                    {compact(totalPredictedSales)}
                                </strong>
                                <small>
                                    Predicted units across the forecast period
                                </small>
                            </article>

                            <article>
                                <span>Average daily sales</span>
                                <strong>
                                    {compact(averageDailySales)}
                                </strong>
                                <small>
                                    Average predicted units per day
                                </small>
                            </article>

                            <article>
                                <span>Forecast duration</span>
                                <strong>{forecastDays} days</strong>
                                <small>Daily prediction horizon</small>
                            </article>
                        </div>
                    </section>

                    <section className="forecast-section">
                        <div className="forecast-section-heading">
                            <div>
                                <h3>Daily demand projection</h3>
                                <p>
                                    Predicted sales volume for each forecast
                                    date.
                                </p>
                            </div>

                            <span className="forecast-chart-unit">
                                PREDICTED UNITS
                            </span>
                        </div>

                        <article className="forecast-chart-panel">
                            <div className="forecast-chart-summary">
                                <div>
                                    <span>Forecasted sales</span>
                                    <strong>
                                        {compact(totalPredictedSales)}
                                    </strong>
                                </div>

                                <span className="forecast-chart-badge">
                                    <TrendingUp size={14} />
                                    Daily forecast
                                </span>
                            </div>

                            <ForecastChart data={result} />
                        </article>
                    </section>

                    <section className="forecast-section">
                        <div className="forecast-section-heading">
                            <div>
                                <h3>Daily prediction breakdown</h3>
                                <p>
                                    Individual predicted sales values by date.
                                </p>
                            </div>
                        </div>

                        <article className="forecast-table-panel">
                            <div className="forecast-table-header">
                                <span>FORECAST DATE</span>
                                <span>PREDICTED SALES</span>
                            </div>

                            {result.length > 0 ? (
                                result.map((item) => (
                                    <div
                                        className="forecast-table-row"
                                        key={item.date}
                                    >
                                        <span>
                                            <CalendarDays size={15} />

                                            {new Date(
                                                `${item.date}T00:00:00`
                                            ).toLocaleDateString("en-GB", {
                                                day: "2-digit",
                                                month: "short",
                                                year: "numeric",
                                            })}
                                        </span>

                                        <strong>
                                            {number(item.predicted_sales)}
                                        </strong>
                                    </div>
                                ))
                            ) : (
                                <div className="forecast-empty">
                                    No predictions found for the selected
                                    filters.
                                </div>
                            )}
                        </article>
                    </section>

                    <section className="forecast-model-note">
                        <div className="forecast-model-note-icon">
                            <Sparkles size={20} />
                        </div>

                        <div>
                            <strong>
                                Powered by {metadata.forecasting.model}
                            </strong>

                            <p>
                                Independent holdout WAPE:{" "}
                                {metadata.forecasting.holdout_wape_percent.toFixed(
                                    2
                                )}
                                % · Holdout MAE:{" "}
                                {compact(metadata.forecasting.holdout_mae)}
                            </p>
                        </div>
                    </section>
                </>
            )}

            {result === null && !loading && !error && (
                <div className="forecast-empty">
                    Configure your forecast and generate predictions to see
                    the results.
                </div>
            )}
        </div>
    );
}
