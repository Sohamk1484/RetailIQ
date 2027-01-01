
import { useEffect, useState } from "react";

import {
    Activity,
    AlertCircle,
    BarChart3,
    CheckCircle2,
    Database,
    Layers3,
    RefreshCw,
    ShieldCheck,
    Target,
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
        measure?: string;
    };
    forecasting: {
        model: string;
        strategy?: string;
        horizon_days?: number;
        validation_mae: number;
        validation_rmse: number;
        validation_wape_percent: number;
        holdout_mae: number;
        holdout_rmse: number;
        holdout_wape_percent: number;
    };
    analytics_database?: boolean;
}

const API =
    import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function fetchMetadata(): Promise<Metadata> {
    const response = await fetch(`${API}/api/v1/metadata`);

    if (!response.ok) {
        throw new Error(`Metadata request failed (${response.status})`);
    }

    return response.json() as Promise<Metadata>;
}

function formatNumber(value: number) {
    return new Intl.NumberFormat("en-US", {
        maximumFractionDigits: 0,
    }).format(value);
}

function formatDate(value: string) {
    return new Date(`${value}T00:00:00`).toLocaleDateString("en-GB", {
        day: "2-digit",
        month: "short",
        year: "numeric",
    });
}

function LoadingState() {
    return (
        <div className="model-state">
            <div className="model-spinner" />
            <h2>Loading model intelligence</h2>
            <p>Retrieving model evaluation and dataset information...</p>
        </div>
    );
}

function MetricCard({
    label,
    value,
    description,
}: {
    label: string;
    value: string;
    description: string;
}) {
    return (
        <article className="model-metric-card">
            <span>{label}</span>
            <strong>{value}</strong>
            <small>{description}</small>
        </article>
    );
}

export default function Model() {
    const [metadata, setMetadata] = useState<Metadata | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    async function loadMetadata() {
        try {
            setLoading(true);
            setError("");

            const result = await fetchMetadata();
            setMetadata(result);
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Unable to load model information."
            );
        } finally {
            setLoading(false);
        }
    }

    useEffect(() => {
        void loadMetadata();
    }, []);

    if (loading) {
        return <LoadingState />;
    }

    if (error || !metadata) {
        return (
            <div className="model-state model-error">
                <AlertCircle size={32} />
                <h2>Unable to load model insights</h2>
                <p>{error || "No model metadata was returned."}</p>

                <button
                    className="model-retry"
                    onClick={() => void loadMetadata()}
                >
                    <RefreshCw size={16} />
                    Retry connection
                </button>
            </div>
        );
    }

    const { dataset, forecasting } = metadata;

    const evaluationMetrics = [
        {
            label: "MAE",
            validation: forecasting.validation_mae,
            holdout: forecasting.holdout_mae,
            description: "Mean Absolute Error",
        },
        {
            label: "RMSE",
            validation: forecasting.validation_rmse,
            holdout: forecasting.holdout_rmse,
            description: "Root Mean Squared Error",
        },
        {
            label: "WAPE",
            validation: forecasting.validation_wape_percent,
            holdout: forecasting.holdout_wape_percent,
            description: "Weighted Absolute Percentage Error",
            percentage: true,
        },
    ];

    return (
        <div className="model-page">
            <section className="model-welcome">
                <div>
                    <div className="model-eyebrow">
                        <span />
                        MACHINE LEARNING INTELLIGENCE
                    </div>

                    <h2>Model insights</h2>

                    <p>
                        Explore the forecasting architecture, evaluation
                        methodology and measured predictive performance
                        powering RetailIQ.
                    </p>
                </div>

                <div className="model-status">
                    <span />
                    MODEL EVALUATED
                </div>
            </section>

            <section className="model-hero-card">
                <div className="model-hero-content">
                    <div className="model-hero-icon">
                        <Layers3 size={25} />
                    </div>

                    <span className="model-hero-label">
                        FORECASTING ENGINE
                    </span>

                    <h3>{forecasting.model}</h3>

                    <p>
                        A gradient-boosting machine-learning model used
                        for retail demand forecasting through a
                        recursive multi-step prediction strategy.
                    </p>

                    <div className="model-hero-tags">
                        <span>Gradient Boosting</span>
                        <span>Time Series Forecasting</span>
                        <span>Multi-step Prediction</span>
                    </div>
                </div>

                <div className="model-architecture">
                    <div className="model-architecture-node">
                        <Database size={20} />
                        <strong>Historical data</strong>
                        <small>Retail sales records</small>
                    </div>

                    <div className="model-architecture-line">
                        <span />
                    </div>

                    <div className="model-architecture-node model-node-highlight">
                        <Activity size={20} />
                        <strong>LightGBM</strong>
                        <small>Forecasting model</small>
                    </div>

                    <div className="model-architecture-line">
                        <span />
                    </div>

                    <div className="model-architecture-node">
                        <TrendingUp size={20} />
                        <strong>Demand forecast</strong>
                        <small>Daily predictions</small>
                    </div>
                </div>
            </section>

            <section className="model-section">
                <div className="model-section-heading">
                    <div>
                        <h3>Model evaluation</h3>
                        <p>
                            Validation and independent holdout
                            performance comparison.
                        </p>
                    </div>

                    <span className="model-section-tag">
                        ACTUAL EVALUATION RESULTS
                    </span>
                </div>

                <div className="model-evaluation-grid">
                    {evaluationMetrics.map((metric) => (
                        <article
                            className="model-evaluation-card"
                            key={metric.label}
                        >
                            <div className="model-evaluation-heading">
                                <div>
                                    <h4>{metric.label}</h4>
                                    <p>{metric.description}</p>
                                </div>

                                <Target size={19} />
                            </div>

                            <div className="model-evaluation-values">
                                <div>
                                    <span>Validation</span>
                                    <strong>
                                        {metric.percentage
                                            ? `${metric.validation.toFixed(2)}%`
                                            : metric.validation.toFixed(3)}
                                    </strong>
                                </div>

                                <div>
                                    <span>Holdout</span>
                                    <strong>
                                        {metric.percentage
                                            ? `${metric.holdout.toFixed(2)}%`
                                            : metric.holdout.toFixed(3)}
                                    </strong>
                                </div>
                            </div>
                        </article>
                    ))}
                </div>
            </section>

            <section className="model-section">
                <div className="model-section-heading">
                    <div>
                        <h3>Understanding the metrics</h3>
                        <p>
                            What each evaluation measure tells us
                            about forecasting performance.
                        </p>
                    </div>
                </div>

                <div className="model-explanation-grid">
                    <article className="model-explanation-card">
                        <div className="model-explanation-icon">
                            <Target size={20} />
                        </div>
                        <h4>Mean Absolute Error</h4>
                        <p>
                            Measures the average absolute difference
                            between actual and predicted sales.
                            Lower values indicate smaller average
                            prediction errors.
                        </p>
                    </article>

                    <article className="model-explanation-card">
                        <div className="model-explanation-icon">
                            <BarChart3 size={20} />
                        </div>
                        <h4>Root Mean Squared Error</h4>
                        <p>
                            Measures prediction error while assigning
                            greater weight to larger errors through
                            squaring before averaging.
                        </p>
                    </article>

                    <article className="model-explanation-card">
                        <div className="model-explanation-icon">
                            <TrendingUp size={20} />
                        </div>
                        <h4>Weighted Absolute Percentage Error</h4>
                        <p>
                            Expresses total absolute prediction error
                            relative to total actual sales, providing
                            a percentage-based accuracy measure.
                        </p>
                    </article>
                </div>
            </section>

            <section className="model-section">
                <div className="model-section-heading">
                    <div>
                        <h3>Forecasting methodology</h3>
                        <p>
                            How the RetailIQ prediction pipeline
                            produces future demand estimates.
                        </p>
                    </div>
                </div>

                <article className="model-method-panel">
                    <div className="model-method-step">
                        <span>01</span>
                        <div>
                            <h4>Historical data foundation</h4>
                            <p>
                                Historical retail sales provide the
                                foundation for learning demand patterns
                                across stores and product families.
                            </p>
                        </div>
                    </div>

                    <div className="model-method-step">
                        <span>02</span>
                        <div>
                            <h4>Machine-learning prediction</h4>
                            <p>
                                LightGBM learns relationships between
                                the engineered input features and
                                historical sales targets.
                            </p>
                        </div>
                    </div>

                    <div className="model-method-step">
                        <span>03</span>
                        <div>
                            <h4>Recursive forecasting</h4>
                            <p>
                                Predictions are generated sequentially,
                                using earlier forecast outputs as inputs
                                for subsequent prediction steps.
                            </p>
                        </div>
                    </div>

                    <div className="model-method-step">
                        <span>04</span>
                        <div>
                            <h4>Evaluation and monitoring</h4>
                            <p>
                                Validation and independent holdout
                                metrics provide separate views of
                                model performance.
                            </p>
                        </div>
                    </div>
                </article>
            </section>

            <section className="model-section">
                <div className="model-section-heading">
                    <div>
                        <h3>Dataset information</h3>
                        <p>
                            Data coverage supporting the forecasting system.
                        </p>
                    </div>

                    <span className="model-section-tag">
                        DATA FOUNDATION
                    </span>
                </div>

                <div className="model-dataset-grid">
                    <MetricCard
                        label="Forecast records"
                        value={formatNumber(dataset.records)}
                        description="Available prediction records"
                    />

                    <MetricCard
                        label="Retail stores"
                        value={formatNumber(dataset.stores)}
                        description="Stores represented in the forecast data"
                    />

                    <MetricCard
                        label="Product families"
                        value={formatNumber(dataset.product_families)}
                        description="Distinct product categories"
                    />

                    <MetricCard
                        label="Forecast horizon"
                        value={`${dataset.forecast_days} days`}
                        description="Available daily prediction period"
                    />
                </div>

                <article className="model-dataset-period">
                    <div>
                        <Database size={19} />
                        <strong>Forecast dataset coverage</strong>
                    </div>

                    <span>
                        {formatDate(dataset.start_date)} —{" "}
                        {formatDate(dataset.end_date)}
                    </span>
                </article>
            </section>

            <section className="model-integrity-panel">
                <div className="model-integrity-icon">
                    <ShieldCheck size={22} />
                </div>

                <div>
                    <h4>Evaluation transparency</h4>
                    <p>
                        Validation and holdout metrics are displayed
                        separately. Holdout results represent an
                        independent evaluation and should not be
                        interpreted as a guarantee of future performance.
                    </p>
                </div>

                <CheckCircle2
                    size={21}
                    className="model-integrity-check"
                />
            </section>

            <footer className="model-footer">
                <span>
                    <Database size={15} />
                    RetailIQ model intelligence
                </span>

                <span>
                    {forecasting.strategy ||
                        "Recursive multi-step forecasting"}
                </span>
            </footer>
        </div>
    );
}
