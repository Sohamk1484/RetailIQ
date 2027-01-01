
import { useState } from "react";
import { NavLink } from "react-router-dom";
import {
    Activity,
    BrainCircuit,
    Home,
    LayoutDashboard,
    Menu,
    Store,
    TrendingUp,
    X,
} from "lucide-react";

const navigation = [
    {
        label: "WORKSPACE",
        items: [
            { name: "Home", path: "/", icon: Home },
            { name: "Dashboard", path: "/dashboard", icon: LayoutDashboard },
            { name: "Sales Forecast", path: "/forecast", icon: TrendingUp },
        ],
    },
    {
        label: "INTELLIGENCE",
        items: [
            { name: "Store Insights", path: "/stores", icon: Store },
            { name: "Model Insights", path: "/model", icon: BrainCircuit },
        ],
    },
];

export default function Sidebar() {
    const [mobileOpen, setMobileOpen] = useState(false);

    const closeMobileMenu = () => {
        setMobileOpen(false);
    };

    return (
        <>
            <button
                type="button"
                className="mobile-menu-toggle"
                onClick={() => setMobileOpen(!mobileOpen)}
                aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
                aria-expanded={mobileOpen}
                aria-controls="retailiq-sidebar"
            >
                {mobileOpen ? <X size={21} /> : <Menu size={21} />}
            </button>

            {mobileOpen && (
                <button
                    type="button"
                    className="sidebar-overlay"
                    onClick={closeMobileMenu}
                    aria-label="Close navigation menu"
                />
            )}

            <aside
                id="retailiq-sidebar"
                className={`sidebar ${mobileOpen ? "sidebar-mobile-open" : ""}`}
            >
                <div className="sidebar-brand">
                    <div className="brand-mark">
                        <Activity size={22} strokeWidth={2.2} />
                    </div>

                    <div className="brand-copy">
                        <span className="brand-name">RetailIQ</span>
                        <span className="brand-caption">RETAIL INTELLIGENCE</span>
                    </div>
                </div>

                <nav className="sidebar-navigation" aria-label="Main navigation">
                    {navigation.map((group) => (
                        <section className="nav-group" key={group.label}>
                            <h2 className="nav-group-label">{group.label}</h2>

                            <div className="nav-group-items">
                                {group.items.map((item) => {
                                    const Icon = item.icon;

                                    return (
                                        <NavLink
                                            key={item.path}
                                            to={item.path}
                                            end={item.path === "/"}
                                            onClick={closeMobileMenu}
                                            title={item.name}
                                            className={({ isActive }) =>
                                                `nav-item ${isActive ? "active" : ""}`
                                            }
                                        >
                                            <span className="nav-icon">
                                                <Icon size={19} strokeWidth={1.9} />
                                            </span>

                                            <span className="nav-item-label">{item.name}</span>
                                        </NavLink>
                                    );
                                })}
                            </div>
                        </section>
                    ))}
                </nav>

                <div className="sidebar-bottom">
                    <div className="sidebar-status">
                        <span className="status-indicator" />
                        <span>Analytics system operational</span>
                    </div>

                    <div className="sidebar-footer">
                        <span>RetailIQ Platform</span>
                        <span className="sidebar-version">v1.0</span>
                    </div>
                </div>
            </aside>
        </>
    );
}
