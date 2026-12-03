import { Globe, LogOut, Moon, Sprout, Sun } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { DesktopNavLinks } from "@/components/BottomNav";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/context/AuthContext";

const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "hi", label: "हिन्दी" },
  { code: "kn", label: "ಕನ್ನಡ" },
  { code: "te", label: "తెలుగు" },
  { code: "ta", label: "தமிழ்" },
];

export function Navbar({ dark, onToggleDark }) {
  const { t, i18n } = useTranslation();
  const { user, logout, updateLanguage } = useAuth();

  return (
    <header className="sticky top-0 z-40 border-b bg-card/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3">
        <div className="flex items-center gap-4">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-sm">
              <Sprout className="h-6 w-6" aria-hidden="true" />
            </div>
            <div>
              <span className="text-lg font-extrabold tracking-tight text-foreground">
                {t("appName")}
              </span>
              <p className="hidden text-xs text-muted-foreground lg:block">
                {t("tagline")}
              </p>
            </div>
          </Link>
          {user && <DesktopNavLinks />}
        </div>

        <div className="flex items-center gap-2">
          <label className="flex items-center gap-1.5 rounded-xl border bg-background px-2.5 py-1.5 text-sm">
            <Globe className="h-4 w-4 text-primary" aria-hidden="true" />
            <span className="sr-only">{t("language")}</span>
            <select
              aria-label={t("language")}
              value={i18n.language}
              onChange={(e) => updateLanguage(e.target.value)}
              className="bg-transparent text-sm font-medium focus:outline-none"
            >
              {LANGUAGES.map((lang) => (
                <option key={lang.code} value={lang.code} className="bg-card">
                  {lang.label}
                </option>
              ))}
            </select>
          </label>

          <Button
            variant="outline"
            size="icon"
            onClick={onToggleDark}
            aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}
          >
            {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </Button>

          {user && (
            <Button
              variant="secondary"
              size="sm"
              onClick={logout}
              className="gap-1.5"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
              <span className="hidden sm:inline">{t("logout")}</span>
            </Button>
          )}
        </div>
      </div>
    </header>
  );
}
