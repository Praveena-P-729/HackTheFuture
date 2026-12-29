import { APP_NAME } from "../utils/constants";
import "./Navbar.css";

/**
 * Top application navigation bar.
 */
export function Navbar() {
  return (
    <header className="navbar">
      <div className="navbar__inner">
        <div className="navbar__brand">
          <span className="navbar__mark" aria-hidden="true" />
          <span className="navbar__title">{APP_NAME}</span>
        </div>
        <span className="navbar__tag">
          AI-Powered Project Requirement Clarification System
        </span>
      </div>
    </header>
  );
}
