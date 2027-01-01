
import { Link } from "react-router-dom";
import {
    ArrowRight,
    ArrowUpRight,
    BarChart3,
    BrainCircuit,
    ChartNoAxesCombined,
    Database,
    Layers3,
    ShieldCheck,
    Sparkles,
    Store,
    TrendingUp,
    Zap,
} from "lucide-react";

const capabilities = [
    {
        icon: TrendingUp,
        title: "Demand Forecasting",
        description:
            "Explore daily sales predictions generated through machine learning and historical retail patterns.",
        link: "/forecast",
        label: "Explore forecasts",
    },
    {
        icon: Store,
        title: "Store Intelligence",
        description:
            "Understand store-level performance, compare sales contribution, and identify business patterns.",
        link: "/stores",
        label: "Explore stores",
    },
    {
        icon: BrainCircuit,
        title: "Model Intelligence",
        description:
            "Examine the forecasting methodology, validation results, and independent model evaluation.",
        link: "/model",
        label: "Explore model",
    },
];

const highlights = [
    {
        icon: Database,
        value: "1B+",
        label: "Historical sales records",
    },
    {
        icon: Store,
        value: "54",
        label: "Retail stores",
    },
    {
        icon: Layers3,
        value: "33",
        label: "Product families",
    },
];

export default function Home() {
    return (
        <div className="home-page">
            <section className="home-hero">
                <div className="hero-content">
                    <div className="hero-eyebrow">
                        <Sparkles size={14} />
                        <span>INTELLIGENCE FOR MODERN RETAIL</span>
                    </div>

                    <h2>
                        Turn retail data
                        <br />
                        into <span>smarter decisions.</span>
                    </h2>

                    <p className="hero-description">
                        Understand sales performance, anticipate demand, and uncover
                        meaningful retail insights with a machine-learning-powered
                        analytics platform.
                    </p>

                    <div className="hero-actions">
                        <Link to="/dashboard" className="primary-button">
                            Explore dashboard
                            <ArrowRight size={17} />
                        </Link>

                        <Link to="/forecast" className="secondary-button">
                            View forecasts
                            <ArrowUpRight size={17} />
                        </Link>
                    </div>

                    <div className="hero-trust">
                        <span className="trust-icon">
                            <ShieldCheck size={16} />
                        </span>
                        <span>Built on historical retail data and machine learning</span>
                    </div>
                </div>

                <div className="hero-visual">
                    <div className="visual-glow" />

                    <div className="preview-window">
                        <div className="preview-header">
                            <div className="preview-brand">
                                <div className="preview-brand-icon">
                                    <ChartNoAxesCombined size={16} />
                                </div>
                                <span>RetailIQ Analytics</span>
                            </div>
                            <span className="preview-status">
                                <span />
                                Analytics overview
                            </span>
                        </div>

                        <div className="preview-body">
                            <div className="preview-heading">
                                <div>
                                    <span>PERFORMANCE OVERVIEW</span>
                                    <h3>Sales intelligence</h3>
                                </div>
                                <div className="preview-period">Historical data</div>
                            </div>

                            <div className="preview-metrics">
                                <div className="preview-metric">
                                    <span>Total sales</span>
                                    <strong>1.07B</strong>
                                    <small>Historical sales</small>
                                </div>
                                <div className="preview-metric">
                                    <span>Retail stores</span>
                                    <strong>54</strong>
                                    <small>Across the dataset</small>
                                </div>
                            </div>

                            <div className="preview-chart">
                                <div className="preview-chart-heading">
                                    <span>Sales trend</span>
                                    <span>2013 — 2017</span>
                                </div>

                                <svg
                                    viewBox="0 0 440 150"
                                    role="img"
                                    aria-label="Decorative illustration of a historical sales trend"
                                >
                                    <defs>
                                        <linearGradient
                                            id="homeChartFill"
                                            x1="0"
                                            y1="0"
                                            x2="0"
                                            y2="1"
                                        >
                                            <stop offset="0%" stopColor="#4388ff" stopOpacity=".3" />
                                            <stop offset="100%" stopColor="#4388ff" stopOpacity="0" />
                                        </linearGradient>
                                    </defs>

                                    {[25, 65, 105].map((y) => (
                                        <line
                                            key={y}
                                            x1="0"
                                            y1={y}
                                            x2="440"
                                            y2={y}
                                            stroke="#e9edf5"
                                            strokeDasharray="4 5"
                                        />
                                    ))}

                                    <path
                                        d="M0 110 C30 100 38 105 60 91 S100 96 120 76 S155 87 180 67 S215 74 240 55 S270 70 300 43 S335 54 360 35 S405 38 440 15 L440 150 L0 150 Z"
                                        fill="url(#homeChartFill)"
                                    />

                                    <path
                                        d="M0 110 C30 100 38 105 60 91 S100 96 120 76 S155 87 180 67 S215 74 240 55 S270 70 300 43 S335 54 360 35 S405 38 440 15"
                                        fill="none"
                                        stroke="#397cf6"
                                        strokeWidth="3"
                                        strokeLinecap="round"
                                    />
                                </svg>

                                <div className="preview-chart-labels">
                                    <span>2013</span>
                                    <span>2014</span>
                                    <span>2015</span>
                                    <span>2016</span>
                                    <span>2017</span>
                                </div>
                            </div>

                            <div className="preview-bottom">
                                <span>
                                    <span className="preview-blue-dot" />
                                    Historical analytics
                                </span>
                                <span>RetailIQ platform</span>
                            </div>
                        </div>
                    </div>

                    <div className="floating-insight">
                        <div className="floating-icon">
                            <Zap size={17} />
                        </div>
                        <div>
                            <strong>Machine learning</strong>
                            <span>Demand forecasting engine</span>
                        </div>
                    </div>
                </div>
            </section>

            <section className="home-highlights">
                <div className="highlights-intro">
                    <span>THE DATA FOUNDATION</span>
                    <h3>Retail at a glance.</h3>
                </div>

                <div className="highlight-items">
                    {highlights.map((item) => {
                        const Icon = item.icon;

                        return (
                            <div className="highlight-item" key={item.label}>
                                <div className="highlight-icon">
                                    <Icon size={19} />
                                </div>
                                <div>
                                    <strong>{item.value}</strong>
                                    <span>{item.label}</span>
                                </div>
                            </div>
                        );
                    })}
                </div>
            </section>

            <section className="home-capabilities">
                <div className="section-heading">
                    <div>
                        <span className="section-eyebrow">EXPLORE THE PLATFORM</span>
                        <h3>Everything you need to understand retail.</h3>
                        <p>
                            Move from historical performance to forward-looking demand
                            intelligence.
                        </p>
                    </div>

                    <Link to="/dashboard" className="text-link">
                        Open workspace <ArrowUpRight size={16} />
                    </Link>
                </div>

                <div className="capability-grid">
                    {capabilities.map((item, index) => {
                        const Icon = item.icon;

                        return (
                            <Link
                                to={item.link}
                                className="capability-card"
                                key={item.title}
                            >
                                <div className="capability-card-top">
                                    <div className="capability-icon">
                                        <Icon size={21} />
                                    </div>
                                    <span className="capability-number">
                                        0{index + 1}
                                    </span>
                                </div>

                                <h4>{item.title}</h4>
                                <p>{item.description}</p>

                                <span className="capability-link">
                                    {item.label}
                                    <ArrowRight size={15} />
                                </span>
                            </Link>
                        );
                    })}
                </div>
            </section>

            <section className="home-bottom-banner">
                <div>
                    <span className="section-eyebrow">MAKE DATA WORK FOR YOU</span>
                    <h3>Better visibility. Smarter retail decisions.</h3>
                    <p>
                        Start exploring the analytics and forecasting capabilities of
                        RetailIQ.
                    </p>
                </div>

                <Link to="/dashboard" className="primary-button">
                    Enter workspace <BarChart3 size={17} />
                </Link>
            </section>
        </div>
    );
}
