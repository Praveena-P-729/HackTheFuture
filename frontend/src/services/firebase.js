import { getApps, initializeApp } from "firebase/app";
import {
  getAuth,
  GoogleAuthProvider,
  signInWithPopup,
  signOut,
} from "firebase/auth";

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY || "",
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || "",
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || "",
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET || "",
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID || "",
  appId: import.meta.env.VITE_FIREBASE_APP_ID || "",
};

/**
 * Returns true when all required Firebase Web SDK env variables are set.
 */
export function isFirebaseConfigured() {
  return Boolean(
    firebaseConfig.apiKey &&
      firebaseConfig.authDomain &&
      firebaseConfig.projectId &&
      firebaseConfig.appId
  );
}

function getFirebaseAuth() {
  if (!isFirebaseConfigured()) {
    throw new Error(
      "Firebase is not configured yet. Add VITE_FIREBASE_API_KEY, VITE_FIREBASE_AUTH_DOMAIN, VITE_FIREBASE_PROJECT_ID, and VITE_FIREBASE_APP_ID to frontend/.env, and FIREBASE_WEB_API_KEY to backend/.env."
    );
  }
  const app = getApps().length > 0 ? getApps()[0] : initializeApp(firebaseConfig);
  return getAuth(app);
}

/**
 * Open the Firebase Google Sign-In popup and return a verified Firebase ID token.
 */
export async function signInWithGoogleFirebase() {
  const auth = getFirebaseAuth();
  const provider = new GoogleAuthProvider();
  provider.setCustomParameters({ prompt: "select_account" });

  try {
    const result = await signInWithPopup(auth, provider);
    const idToken = await result.user.getIdToken(true);
    return {
      idToken,
      email: result.user.email || "",
      displayName: result.user.displayName || "",
    };
  } catch (err) {
    const code = err?.code || "";
    if (code === "auth/popup-closed-by-user") {
      throw new Error("Google sign-in popup was closed before finishing.");
    }
    if (code === "auth/popup-blocked") {
      throw new Error(
        "Google sign-in popup was blocked by your browser. Please allow popups for this site and try again."
      );
    }
    if (code === "auth/unauthorized-domain") {
      throw new Error(
        "This domain is not authorized in Firebase Console. Add 'localhost' and '127.0.0.1' under Authentication > Settings > Authorized domains (without http:// or port)."
      );
    }
    if (code === "auth/configuration-not-found") {
      throw new Error(
        "Firebase Authentication is not enabled yet for project 'hackthefuture-9956e'. Open Firebase Console → Authentication → click 'Get started' → Sign-in method → Google → Enable → Save, then try again."
      );
    }
    throw new Error(
      err instanceof Error && err.message
        ? err.message
        : "Firebase Google Sign-In failed. Please try again."
    );
  }
}

export async function signOutFirebase() {
  if (!isFirebaseConfigured()) return;
  try {
    const auth = getFirebaseAuth();
    await signOut(auth);
  } catch {
    // Ignore Firebase sign-out errors when clearing local session
  }
}
