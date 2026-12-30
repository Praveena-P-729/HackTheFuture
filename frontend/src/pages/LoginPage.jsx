import { useEffect, useRef, useState } from "react";
import { Button } from "../components/Button";
import { LogoMark } from "../components/Icons";
import { InputField } from "../components/InputField";
import {
  fetchAuthConfig,
  loginWithEmail,
  loginWithGoogle,
  registerAccount,
} from "../services/authService";
import { APP_NAME, APP_TAGLINE } from "../utils/constants";
import "./LoginPage.css";

const ROLES = [
  {
    id: "owner",
    title: "Project Owner",
    desc: "Full access: analyze, edit, approve & delete",
  },
  {
    id: "viewer",
    title: "Reviewer / Viewer",
    desc: "Read-only: inspect briefs, coverage & export",
  },
];

function loadGoogleScript() {
  return new Promise((resolve, reject) => {
    if (window.google?.accounts?.id) {
      resolve(true);
      return;
    }
    const existing = document.querySelector('script[data-google-gsi="true"]');
    if (existing) {
      existing.addEventListener("load", () => resolve(true));
      existing.addEventListener("error", () => reject(new Error("Failed to load Google Sign-In.")));
      return;
    }
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.defer = true;
    script.dataset.googleGsi = "true";
    script.onload = () => resolve(true);
    script.onerror = () => reject(new Error("Failed to load Google Sign-In script."));
    document.head.appendChild(script);
  });
}

/**
 * Login & Registration page supporting both roles (Project Owner & Reviewer/Viewer)
 * and Google Identity Services authentication.
 */
export function LoginPage({ onAuthenticated }) {
  const [mode, setMode] = useState("login"); // "login" | "register"
  const [role, setRole] = useState("owner");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");

  const [googleClientId, setGoogleClientId] = useState(
    import.meta.env.VITE_GOOGLE_CLIENT_ID || ""
  );
  const [googleEnabled, setGoogleEnabled] = useState(false);
  const googleBtnRef = useRef(null);
  const roleRef = useRef(role);
  roleRef.current = role;

  useEffect(() => {
    let mounted = true;
    fetchAuthConfig()
      .then((res) => {
        if (!mounted) return;
        const cfg = res?.data;
        const id = cfg?.google_client_id || import.meta.env.VITE_GOOGLE_CLIENT_ID || "";
        setGoogleClientId(id);
        setGoogleEnabled(Boolean(cfg?.google_enabled && id));
      })
      .catch(() => {
        if (!mounted) return;
        setGoogleEnabled(false);
      });
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    if (!googleEnabled || !googleClientId || !googleBtnRef.current) return;
    let active = true;
    loadGoogleScript()
      .then(() => {
        if (!active || !window.google?.accounts?.id || !googleBtnRef.current) return;
        window.google.accounts.id.initialize({
          client_id: googleClientId,
          callback: async (response) => {
            if (!response?.credential) return;
            setError("");
            setIsSubmitting(true);
            try {
              const res = await loginWithGoogle({
                idToken: response.credential,
                role: roleRef.current,
              });
              onAuthenticated(res.data.access_token, res.data.user);
            } catch (err) {
              setError(
                err instanceof Error ? err.message : "Google Sign-In failed."
              );
            } finally {
              setIsSubmitting(false);
            }
          },
        });
        googleBtnRef.current.innerHTML = "";
        window.google.accounts.id.renderButton(googleBtnRef.current, {
          theme: "outline",
          size: "large",
          width: 380,
          text: "continue_with",
        });
      })
      .catch(() => {
        if (active) setGoogleEnabled(false);
      });
    return () => {
      active = false;
    };
  }, [googleEnabled, googleClientId, onAuthenticated]);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setIsSubmitting(true);
    try {
      const res =
        mode === "register"
          ? await registerAccount({
              fullName: fullName.trim(),
              email: email.trim(),
              password,
              role,
            })
          : await loginWithEmail({
              email: email.trim(),
              password,
            });
      onAuthenticated(res.data.access_token, res.data.user);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Authentication failed. Please try again."
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-brand">
          <LogoMark />
          <div>
            <div className="login-brand__name">{APP_NAME}</div>
            <div className="login-brand__sub">{APP_TAGLINE}</div>
          </div>
        </div>

        <div>
          <div className="login-tabs" role="tablist">
            <button
              type="button"
              role="tab"
              aria-selected={mode === "login"}
              className={`login-tab ${mode === "login" ? "login-tab--active" : ""}`}
              onClick={() => {
                setMode("login");
                setError("");
              }}
            >
              Sign In
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === "register"}
              className={`login-tab ${mode === "register" ? "login-tab--active" : ""}`}
              onClick={() => {
                setMode("register");
                setError("");
              }}
            >
              Create Account
            </button>
          </div>
        </div>

        <div>
          <div
            style={{
              fontSize: "var(--text-xs)",
              fontWeight: 600,
              color: "var(--color-text-secondary)",
              marginBottom: "8px",
            }}
          >
            {mode === "register" ? "Select Your Role" : "Role (used for new Google accounts)"}
          </div>
          <div className="login-role-grid">
            {ROLES.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`login-role-btn ${role === item.id ? "login-role-btn--active" : ""}`}
                onClick={() => setRole(item.id)}
              >
                <span className="login-role-btn__title">{item.title}</span>
                <span className="login-role-btn__desc">{item.desc}</span>
              </button>
            ))}
          </div>
        </div>

        {error && (
          <div className="login-error" role="alert">
            {error}
          </div>
        )}

        <form className="login-form" onSubmit={handleSubmit}>
          {mode === "register" && (
            <InputField
              id="auth-full-name"
              label="Full Name"
              placeholder="e.g., Praveena P"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              required
              disabled={isSubmitting}
            />
          )}

          <InputField
            id="auth-email"
            type="email"
            label="Email Address"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            disabled={isSubmitting}
          />

          <InputField
            id="auth-password"
            type="password"
            label="Password"
            placeholder={mode === "register" ? "Minimum 6 characters" : "Enter your password"}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            disabled={isSubmitting}
          />

          <Button
            type="submit"
            variant="primary"
            className="login-submit-btn"
            disabled={isSubmitting}
          >
            {isSubmitting
              ? "Please wait..."
              : mode === "register"
                ? `Create ${role === "owner" ? "Project Owner" : "Viewer"} Account`
                : "Sign In"}
          </Button>
        </form>

        <div className="login-divider">OR</div>

        <div className="login-google-wrap">
          {googleEnabled ? (
            <div ref={googleBtnRef} />
          ) : (
            <div className="login-google-note">
              <Button
                type="button"
                variant="secondary"
                className="login-submit-btn"
                onClick={() =>
                  setError(
                    "Google Sign-In is ready but not yet configured. Add GOOGLE_CLIENT_ID in backend/.env and VITE_GOOGLE_CLIENT_ID in frontend/.env, then restart the servers."
                  )
                }
              >
                Continue with Google
              </Button>
              <div style={{ marginTop: "6px" }}>
                Requires <code>GOOGLE_CLIENT_ID</code> in <code>backend/.env</code> &amp;{" "}
                <code>VITE_GOOGLE_CLIENT_ID</code> in <code>frontend/.env</code>.
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
