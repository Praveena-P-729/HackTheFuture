import { useState } from "react";
import { Sidebar } from "../components/Sidebar";
import { Topbar } from "../components/Topbar";
import "./MainLayout.css";

/**
 * Application shell combining the sidebar, topbar, and main content area.
 */
export function MainLayout({ activePage, pageTitle, onNavigate, user, onLogout, children }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <div className="app-shell">
      <Sidebar
        activePage={activePage}
        onNavigate={onNavigate}
        isOpen={mobileMenuOpen}
        onClose={() => setMobileMenuOpen(false)}
      />

      <div className="app-shell__content">
        <Topbar
          title={pageTitle}
          onOpenMenu={() => setMobileMenuOpen(true)}
          user={user}
          onLogout={onLogout}
        />
        <main className="app-shell__main">{children}</main>
      </div>
    </div>
  );
}
