import { APP_NAME, APP_TAGLINE } from "../utils/constants";
import { Button } from "./Button";
import { MenuIcon } from "./Icons";
import { StatusBadge } from "./StatusBadge";
import "./Topbar.css";

/**
 * Top application bar showing breadcrumb/title, active user role, sign out, and mobile menu trigger.
 */
export function Topbar({ title, onOpenMenu, user, onLogout }) {
  return (
    <header className="topbar">
      <div className="topbar__left">
        <button
          type="button"
          className="topbar__menu-btn"
          onClick={onOpenMenu}
          aria-label="Open navigation menu"
        >
          <MenuIcon />
        </button>

        <div>
          <div className="topbar__breadcrumb">
            <span>{APP_NAME}</span>
            <span aria-hidden="true">/</span>
            <span>{title}</span>
          </div>
          <div className="topbar__title">{title}</div>
        </div>
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
        {user ? (
          <>
            <StatusBadge
              status={user.role === "owner" ? "success" : "info"}
              label={user.role === "owner" ? "Owner" : "Viewer"}
            />
            <span className="topbar__description">{user.full_name}</span>
            <Button variant="secondary" onClick={onLogout}>
              Sign Out
            </Button>
          </>
        ) : (
          <div className="topbar__description">{APP_TAGLINE}</div>
        )}
      </div>
    </header>
  );
}
