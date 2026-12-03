import {
  BarChart3,
  CloudSun,
  FlaskConical,
  Home,
  Leaf,
  Sprout,
  TrendingUp,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import { NavLink } from "react-router-dom";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { to: "/", key: "dashboard", icon: Home },
  { to: "/disease", key: "diseaseDetect", icon: Leaf },
  { to: "/crop", key: "cropRecommend", icon: Sprout },
  { to: "/fertilizer", key: "fertilizer", icon: FlaskConical },
  { to: "/yield", key: "yieldPredict", icon: BarChart3 },
  { to: "/weather", key: "weather", icon: CloudSun },
  { to: "/market", key: "market", icon: TrendingUp },
];

export function BottomNav() {
  const { t } = useTranslation();

  return (
    <nav
      aria-label="Primary mobile navigation"
      className="fixed bottom-0 left-0 right-0 z-40 border-t bg-card/95 backdrop-blur md:hidden"
    >
      <div className="grid grid-cols-5 gap-1 px-2 py-1.5">
        {NAV_ITEMS.slice(0, 5).map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                cn(
                  "flex flex-col items-center justify-center rounded-xl py-1.5 text-[11px] font-medium transition-colors",
                  isActive ? "bg-primary/10 text-primary" : "text-muted-foreground"
                )
              }
            >
              <Icon className="mb-0.5 h-5 w-5" aria-hidden="true" />
              <span className="truncate max-w-[64px]">{t(item.key)}</span>
            </NavLink>
          );
        })}
      </div>
    </nav>
  );
}

export function DesktopNavLinks() {
  const { t } = useTranslation();
  return (
    <nav aria-label="Primary navigation" className="hidden items-center gap-1 md:flex">
      {NAV_ITEMS.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/"}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-sm font-medium transition-colors",
                isActive
                  ? "bg-primary text-primary-foreground shadow-sm"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground"
              )
            }
          >
            <Icon className="h-4 w-4" aria-hidden="true" />
            <span>{t(item.key)}</span>
          </NavLink>
        );
      })}
    </nav>
  );
}
