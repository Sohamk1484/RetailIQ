
import { useLocation } from "react-router-dom";

const pageTitles: Record<string, { title: string; subtitle: string }> = {
    "/": {
        title: "Welcome to RetailIQ",
        subtitle: "Your retail intelligence workspace",
    },
    "/dashboard": {
        title: "Executive Dashboard",
        subtitle: "A comprehensive view of retail performance",
    },
    "/forecast": {
        title: "Sales Forecast",
        subtitle: "AI-powered demand forecasting and predictions",
    },
    "/stores": {
        title: "Store Insights",
        subtitle: "Explore store-level sales performance",
    },
    "/model": {
        title: "Model Insights",
        subtitle: "Forecasting methodology and model evaluation",
    },
};

export default function Topbar() {
    const location = useLocation();

    const page = pageTitles[location.pathname] ?? {
        title: "RetailIQ",
        subtitle: "Retail intelligence platform",
    };

    return (
        <header className="topbar">
            <div className="topbar-heading">
                <span className="topbar-eyebrow">
                    RETAIL INTELLIGENCE PLATFORM
                </span>
                <h1>{page.title}</h1>
                <p>{page.subtitle}</p>
            </div>
        </header>
    );
}
