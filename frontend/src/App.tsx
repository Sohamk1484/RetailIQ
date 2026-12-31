
import { useEffect, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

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

interface Store {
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
  stores: Store[];
  families: Family[];
  forecast: ForecastOverview;
}

async function fetchJSON<T>(path: string): Promise<T> {
  const response = await fetch(`${API}${path}`);

  if (!response.ok) {
    throw new Error(`API request failed: ${path} (${response.status})`);
  }

  return response.json() as Promise<T>;
}

const number = (value: number) =>
  new Intl.NumberFormat("en-US", {
    maximumFractionDigits: 0,
  }).format(value);

const compact = (value: number) =>
  new Intl.NumberFormat("en-US", {
    notation: "compact",
    maximumFractionDigits: 2,
  }).format(value);

function LineChart({ data }: { data: Trend[] }) {
  if (!data.length) return <p>No trend data available.</p>;

  const width = 720;
  const height = 230;
  const padding = 25;

  const values = data.map((item) => item.total_sales);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;

  const points = values.map((value, index) => {
    const x = padding + (index / Math.max(values.length - 1, 1)) *
      (width - padding * 2);
    const y = height - padding -
      ((value - min) / range) * (height - padding * 2);

    return `${x},${y}`;
  });

  return (
    <div className="chart-container">
      <svg viewBox={`0 0 ${width} ${height}`} role="img"
        aria-label="Monthly historical sales trend">
        {[0, 1, 2, 3].map((line) => {
          const y = padding + line * ((height - padding * 2) / 3);
          return (
            <line key={line} x1={padding} y1={y}
              x2={width - padding} y2={y}
              className="chart-grid" />
          );
        })}
        <polyline
          points={points.join(" ")}
          className="chart-line"
          fill="none"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <div className="chart-labels">
        <span>{data[0].period}</span>
        <span>{data[Math.floor(data.length / 2)].period}</span>
        <span>{data[data.length - 1].period}</span>
      </div>
    </div>
  );
}

function BarChart({
  items,
}: {
  items: { name: string; value: number }[];
}) {
  const maximum = Math.max(...items.map((item) => item.value), 1);

  return (
    <div className="bar-list">
      {items.map((item, index) => (
        <div className="bar-item" key={item.name}>
          <div className="bar-heading">
            <span>{index + 1}. {item.name}</span>
            <strong>{compact(item.value)}</strong>
          </div>
          <div className="bar-track">
            <div
              className="bar-fill"
              style={{ width: `${(item.value / maximum) * 100}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

function App() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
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
          fetchJSON<{ stores: Store[] }>(
            "/api/v1/analytics/historical/stores?limit=5"
          ),
          fetchJSON<{ families: Family[] }>(
            "/api/v1/analytics/historical/families?limit=5"
          ),
          fetchJSON<ForecastOverview>(
            "/api/v1/analytics/overview"
          ),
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
          err instanceof Error ? err.message : "Unable to load dashboard."
        );
      } finally {
        setLoading(false);
      }
    }

    loadDashboard();
  }, []);

  if (loading) {
    return (
      <main className="loading-screen">
        <div className="loader" />
        <h2>Loading RetailIQ</h2>
        <p>Connecting to forecasting and analytics services...</p>
      </main>
    );
  }

  if (error || !data) {
    return (
      <main className="error-screen">
        <h1>Unable to load RetailIQ</h1>
        <p>{error}</p>
        <p>Check that the FastAPI backend is running on port 8000.</p>
        <button onClick={() => window.location.reload()}>
          Retry connection
        </button>
      </main>
    );
  }

  const { metadata, historical, trends, stores, families, forecast } = data;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">R</div>
          <div>
            <h2>RetailIQ</h2>
            <span>RETAIL INTELLIGENCE</span>
          </div>
        </div>

        <div className="nav-section">
          <p className="nav-heading">WORKSPACE</p>
          <a className="nav-link active" href="#overview">◫ Overview</a>
          <a className="nav-link" href="#historical">↗ Historical Sales</a>
          <a className="nav-link" href="#forecast">◷ Forecasting</a>
          <a className="nav-link" href="#performance">▤ Performance</a>
        </div>

        <div className="sidebar-bottom">
          <div className="connection-status">
            <span className="status-dot" />
            API Connected
          </div>
          <p>RetailIQ v1.1.0</p>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="eyebrow">BUSINESS INTELLIGENCE</p>
            <h1>Executive Overview</h1>
            <p className="subtitle">
              Historical insights and predictive retail analytics.
            </p>
          </div>
          <div className="topbar-right">
            <span className="live-indicator">● LIVE DATA</span>
            <div className="avatar">RI</div>
          </div>
        </header>

        <section id="overview" className="section">
          <div className="section-heading">
            <div>
              <h2>Business Overview</h2>
              <p>Historical retail performance across all stores.</p>
            </div>
            <span className="date-label">
              {historical.start_date} — {historical.end_date}
            </span>
          </div>

          <div className="kpi-grid">
            <article className="kpi-card">
              <span className="kpi-label">TOTAL HISTORICAL SALES</span>
              <strong>{compact(historical.total_historical_sales)}</strong>
              <span className="kpi-description">Total units sold</span>
            </article>

            <article className="kpi-card">
              <span className="kpi-label">AVERAGE DAILY SALES</span>
              <strong>{compact(historical.average_daily_sales)}</strong>
              <span className="kpi-description">Units per day</span>
            </article>

            <article className="kpi-card">
              <span className="kpi-label">ACTIVE STORES</span>
              <strong>{number(historical.store_count)}</strong>
              <span className="kpi-description">Across the retail network</span>
            </article>

            <article className="kpi-card">
              <span className="kpi-label">PRODUCT FAMILIES</span>
              <strong>{number(historical.product_family_count)}</strong>
              <span className="kpi-description">Distinct product categories</span>
            </article>
          </div>
        </section>

        <section id="historical" className="section">
          <div className="section-heading">
            <div>
              <h2>Historical Sales Trends</h2>
              <p>Monthly sales performance over the observed period.</p>
            </div>
            <span className="chart-unit">UNITS SOLD</span>
          </div>

          <article className="panel">
            <div className="panel-heading">
              <div>
                <h3>Monthly Sales</h3>
                <p>{trends.length} monthly reporting periods</p>
              </div>
              <span className="panel-tag">HISTORICAL</span>
            </div>
            <LineChart data={trends} />
          </article>
        </section>

        <section className="section ranking-grid">
          <article className="panel" id="performance">
            <div className="panel-heading">
              <div>
                <h3>Top Performing Stores</h3>
                <p>Ranked by historical sales volume</p>
              </div>
            </div>
            <div className="ranking-list">
              {stores.map((store, index) => (
                <div className="ranking-row" key={store.store_nbr}>
                  <span className="rank-number">{index + 1}</span>
                  <div className="ranking-name">
                    <strong>Store {store.store_nbr}</strong>
                    <span>{store.city}, {store.state}</span>
                  </div>
                  <strong>{compact(store.total_sales)}</strong>
                </div>
              ))}
            </div>
          </article>

          <article className="panel">
            <div className="panel-heading">
              <div>
                <h3>Top Product Families</h3>
                <p>Historical sales by category</p>
              </div>
            </div>
            <BarChart
              items={families.map((family) => ({
                name: family.family,
                value: family.total_sales,
              }))}
            />
          </article>
        </section>

        <section id="forecast" className="section">
          <div className="section-heading">
            <div>
              <h2>Sales Forecast</h2>
              <p>LightGBM predictions for the upcoming 16 days.</p>
            </div>
            <span className="panel-tag">PREDICTIVE ANALYTICS</span>
          </div>

          <div className="forecast-grid">
            <article className="kpi-card forecast-card">
              <span className="kpi-label">TOTAL PREDICTED SALES</span>
              <strong>{compact(forecast.total_predicted_sales)}</strong>
              <span className="kpi-description">
                Forecast units over {forecast.forecast_days} days
              </span>
            </article>

            <article className="kpi-card forecast-card">
              <span className="kpi-label">AVERAGE DAILY FORECAST</span>
              <strong>{compact(forecast.average_daily_sales)}</strong>
              <span className="kpi-description">Predicted units per day</span>
            </article>

            <article className="panel forecast-chart">
              <div className="panel-heading">
                <div>
                  <h3>Daily Forecast</h3>
                  <p>Predicted sales volume</p>
                </div>
              </div>
              <LineChart
                data={forecast.daily_sales.map((item) => ({
                  period: item.date.slice(5),
                  total_sales: item.predicted_sales,
                }))}
              />
            </article>
          </div>
        </section>

        <section className="section">
          <div className="section-heading">
            <div>
              <h2>Model Performance</h2>
              <p>Independent validation and holdout evaluation.</p>
            </div>
            <span className="panel-tag">LIGHTGBM</span>
          </div>

          <article className="panel">
            <div className="model-header">
              <div>
                <h3>{metadata.forecasting.model}</h3>
                <p>Recursive multi-step forecasting</p>
              </div>
              <span className="model-status">EVALUATED MODEL</span>
            </div>

            <div className="metrics-grid">
              <div className="metric">
                <span>Validation MAE</span>
                <strong>{metadata.forecasting.validation_mae}</strong>
              </div>
              <div className="metric">
                <span>Validation RMSE</span>
                <strong>{metadata.forecasting.validation_rmse}</strong>
              </div>
              <div className="metric">
                <span>Validation WAPE</span>
                <strong>{metadata.forecasting.validation_wape_percent}%</strong>
              </div>
              <div className="metric">
                <span>Holdout MAE</span>
                <strong>{metadata.forecasting.holdout_mae}</strong>
              </div>
              <div className="metric">
                <span>Holdout RMSE</span>
                <strong>{metadata.forecasting.holdout_rmse}</strong>
              </div>
              <div className="metric">
                <span>Holdout WAPE</span>
                <strong>{metadata.forecasting.holdout_wape_percent}%</strong>
              </div>
            </div>
          </article>
        </section>

        <footer className="footer">
          <span>RetailIQ · Retail Sales Intelligence Platform</span>
          <span>
            {number(metadata.dataset.records)} forecast records ·{" "}
            {metadata.dataset.stores} stores ·{" "}
            {metadata.dataset.product_families} product families
          </span>
        </footer>
      </main>
    </div>
  );
}

export default App;
