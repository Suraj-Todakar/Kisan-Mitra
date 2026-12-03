import { createContext, useContext, useEffect, useState } from "react";
import i18n from "@/i18n";
import { api } from "@/lib/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("km_token");
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .get("/auth/me")
      .then((res) => {
        setUser(res.data);
        if (res.data?.preferred_language) {
          i18n.changeLanguage(res.data.preferred_language);
          localStorage.setItem("km_lang", res.data.preferred_language);
        }
      })
      .catch(() => {
        localStorage.removeItem("km_token");
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email, password) => {
    const res = await api.post("/auth/login", { email, password });
    localStorage.setItem("km_token", res.data.access_token);
    setUser(res.data.user);
    return res.data.user;
  };

  const register = async (payload) => {
    const res = await api.post("/auth/register", payload);
    localStorage.setItem("km_token", res.data.access_token);
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = () => {
    localStorage.removeItem("km_token");
    setUser(null);
  };

  const updateLanguage = async (lang) => {
    i18n.changeLanguage(lang);
    localStorage.setItem("km_lang", lang);
    if (user) {
      try {
        const res = await api.patch("/auth/me", { preferred_language: lang });
        setUser(res.data);
      } catch {
        // Ignore network errors while changing UI language locally
      }
    }
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, logout, updateLanguage }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
