"use client";

/**
 * Authentication context.
 *
 * Holds the JWT and the signed-in user.  The token is persisted in
 * localStorage so a page refresh keeps the session, and is sent as a
 * `Bearer` token on every API call (never as a cookie, which would make
 * the API vulnerable to CSRF).
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { authApi, type TokenResponse, type User } from "@/lib/api";

const TOKEN_KEY = "opencheckai.token";
const USER_KEY = "opencheckai.user";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (input: {
    email: string;
    password: string;
    full_name: string;
    institution?: string;
  }) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
  updateProfile: (payload: {
    full_name?: string;
    institution?: string;
    password?: string;
    current_password?: string;
  }) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Restore the session on first mount.
  useEffect(() => {
    let cancelled = false;
    const storedToken = window.localStorage.getItem(TOKEN_KEY);
    const storedUser = window.localStorage.getItem(USER_KEY);

    if (storedToken) {
      setToken(storedToken);
      if (storedUser) {
        try {
          setUser(JSON.parse(storedUser) as User);
        } catch {
          window.localStorage.removeItem(USER_KEY);
        }
      }
      // Verify the token is still valid.
      authApi
        .me(storedToken)
        .then((fresh) => {
          if (cancelled) return;
          setUser(fresh);
          window.localStorage.setItem(USER_KEY, JSON.stringify(fresh));
        })
        .catch(() => {
          if (cancelled) return;
          window.localStorage.removeItem(TOKEN_KEY);
          window.localStorage.removeItem(USER_KEY);
          setToken(null);
          setUser(null);
        })
        .finally(() => {
          if (!cancelled) setIsLoading(false);
        });
    } else {
      setIsLoading(false);
    }

    return () => {
      cancelled = true;
    };
  }, []);

  const persist = useCallback((data: TokenResponse) => {
    window.localStorage.setItem(TOKEN_KEY, data.access_token);
    window.localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
  }, []);

  const login = useCallback(
    async (email: string, password: string) => {
      const data = await authApi.login({ email, password });
      persist(data);
    },
    [persist],
  );

  const register = useCallback(
    async (input: {
      email: string;
      password: string;
      full_name: string;
      institution?: string;
    }) => {
      const data = await authApi.register(input);
      persist(data);
    },
    [persist],
  );

  const logout = useCallback(() => {
    window.localStorage.removeItem(TOKEN_KEY);
    window.localStorage.removeItem(USER_KEY);
    setToken(null);
    setUser(null);
  }, []);

  const refreshUser = useCallback(async () => {
    if (!token) return;
    const fresh = await authApi.me(token);
    setUser(fresh);
    window.localStorage.setItem(USER_KEY, JSON.stringify(fresh));
  }, [token]);

  const updateProfile = useCallback(
    async (payload: {
      full_name?: string;
      institution?: string;
      password?: string;
      current_password?: string;
    }) => {
      if (!token) throw new Error("Not authenticated");
      const fresh = await authApi.updateProfile(token, payload);
      setUser(fresh);
      window.localStorage.setItem(USER_KEY, JSON.stringify(fresh));
    },
    [token],
  );

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      token,
      isLoading,
      isAuthenticated: Boolean(user && token),
      login,
      register,
      logout,
      refreshUser,
      updateProfile,
    }),
    [user, token, isLoading, login, register, logout, refreshUser, updateProfile],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside an <AuthProvider>");
  }
  return context;
}
