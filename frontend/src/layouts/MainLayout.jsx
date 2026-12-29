import { Navbar } from "../components/Navbar";
import "./MainLayout.css";

/**
 * Primary page layout wrapper with header and footer.
 */
export function MainLayout({ children }) {
  return (
    <div className="layout">
      <Navbar />
      <main className="layout__main">{children}</main>
      <footer className="layout__footer">
        BriefReady &middot; HACKTHE FUTURE &middot; Module 01 Foundation
      </footer>
    </div>
  );
}
