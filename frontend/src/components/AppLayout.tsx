
import { Outlet } from "react-router-dom";

import Sidebar from "./Sidebar";

import Topbar from "./Topbar";

export default function AppLayout() {
    return (
        <div className="app-layout">
            <Sidebar />
            <div className="main-panel">
                <Topbar />
                <main className="page-content">
                    <Outlet />
                </main>
                <footer className="app-footer">
                    <span>© 2027 RetailIQ</span>
                    <span>Retail intelligence, powered by machine learning.</span>
                </footer>
            </div>
        </div>
    );
}
