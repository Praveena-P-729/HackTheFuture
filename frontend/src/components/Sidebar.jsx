import { APP_NAME, NAV_ITEMS } from "../utils/constants";
import {
  AnalysisIcon,
  BriefsIcon,
  CheckCircleIcon,
  CloseIcon,
  GuideIcon,
  LogoMark,
  OverviewIcon,
  SettingsIcon,
} from "./Icons";
import "./Sidebar.css";

const NAV_ICONS = {
  overview: OverviewIcon,
  "new-analysis": AnalysisIcon,
  "recent-briefs": BriefsIcon,
  "test-cases": CheckCircleIcon,
  "how-it-works": GuideIcon,
  settings: SettingsIcon,
};

/**
 * Primary application sidebar with navigation items and mobile drawer support.
 */
export function Sidebar({ activePage, onNavigate, isOpen, onClose }) {
  function handleSelect(pageId) {
    onNavigate(pageId);
    onClose();
  }

  return (
    <>
      {isOpen && (
        <div
          className="sidebar-backdrop"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={`sidebar ${isOpen ? "sidebar--open" : ""}`.trim()}
        aria-label="Primary Navigation"
      >
        <div className="sidebar__header">
          <div className="sidebar__brand">
            <LogoMark />
            <span className="sidebar__name">{APP_NAME}</span>
          </div>
          <button
            type="button"
            className="sidebar__close"
            onClick={onClose}
            aria-label="Close navigation menu"
          >
            <CloseIcon />
          </button>
        </div>

        <nav className="sidebar__nav">
          <span className="sidebar__section-label">Workspace</span>
          {NAV_ITEMS.map((item) => {
            const Icon = NAV_ICONS[item.id] || OverviewIcon;
            const isActive = activePage === item.id;

            return (
              <button
                key={item.id}
                type="button"
                className={`sidebar__link ${
                  isActive ? "sidebar__link--active" : ""
                }`.trim()}
                aria-current={isActive ? "page" : undefined}
                onClick={() => handleSelect(item.id)}
              >
                <Icon />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar__footer">
          Requirement Clarity
        </div>
      </aside>
    </>
  );
}
