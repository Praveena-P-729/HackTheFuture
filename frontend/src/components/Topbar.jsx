import { APP_NAME, APP_TAGLINE } from "../utils/constants";
import { MenuIcon } from "./Icons";
import "./Topbar.css";

/**
 * Top application bar showing current page breadcrumb/title and mobile menu trigger.
 */
export function Topbar({ title, onOpenMenu }) {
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

      <div className="topbar__description">{APP_TAGLINE}</div>
    </header>
  );
}
