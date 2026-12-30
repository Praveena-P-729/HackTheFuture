import { useEffect, useState } from "react";
import { Button } from "../components/Button";
import { LogoMark } from "../components/Icons";
import { InputField } from "../components/InputField";
import {
  fetchAuthConfig,
  loginWithEmail,
  loginWithFirebaseGoogle,
  registerAccount,
} from "../services/authService";
import {
  isFirebaseConfigured,
  signInWithGoogleFirebase,
} from "../services/firebase";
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

/**
 * Login & Registration page supporting both roles (Project Owner & Reviewer/Viewer)
 * and "Continue with Google" powered by Firebase Authentication.
 */
export function LoginPage({ onAuthenticated }) {
  const [mode, setMode] = useState("login"); // "login" | "register"
  const [role, setRole] = useState("owner");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [backendFirebaseReady, setBackendFirebaseReady] = useState(false);

  const clientFirebaseReady = isFirebaseConfigured();

  useEffect(() => {
    let mounted = true;
    fetchAuthConfig()
      .then((res) => {
        if (!mounted) return;
        setBackendFirebaseReady(Boolean(res?.data?.firebase_google_enabled));
      })
      .catch(() => {
        if (!mounted) return;
        setBackendFirebaseReady(false);
      });
    return () => {
      mounted = false;
    };
  }, []);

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

  async function handleGoogleFirebaseClick() {
    setError("");
    if (!clientFirebaseReady || !backendFirebaseReady) {
      setError(
        "Firebase Google Sign-In is ready but not yet configured. Add VITE_FIREBASE_API_KEY, VITE_FIREBASE_AUTH_DOMAIN, VITE_FIREBASE_PROJECT_ID, and VITE_FIREBASE_APP_ID in frontend/.env, plus FIREBASE_WEB_API_KEY in backend/.env, then restart the servers."
      );
      return;
    }

    setIsSubmitting(true);
    try {
      const { idToken } = await signInWithGoogleFirebase();
      const res = await loginWithFirebaseGoogle({ idToken, role });
      onAuthenticated(res.data.access_token, res.data.user);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Firebase Google Sign-In failed."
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

        <div>
          <div
            style={{
              fontSize: "var(--text-xs)",
              fontWeight: 600,
              color: "var(--color-text-secondary)",
              marginBottom: "8px",
            }}
          >
            {mode === "register"
              ? "Select Your Role"
              : "Role (used for new Google accounts)"}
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
            placeholder={
              mode === "register" ? "Minimum 6 characters" : "Enter your password"
            }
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
          <Button
            type="button"
            variant="secondary"
            className="login-submit-btn"
            onClick={handleGoogleFirebaseClick}
            disabled={isSubmitting}
          >
            Continue with Google (Firebase)
          </Button>
          {(!clientFirebaseReady || !backendFirebaseReady) && (
            <div className="login-google-note">
              Configure <code>VITE_FIREBASE_*</code> in{" "}
              <code>frontend/.env</code> and <code>FIREBASE_WEB_API_KEY</code> in{" "}
              <code>backend/.env</code> to enable live Firebase Google Sign-In.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
