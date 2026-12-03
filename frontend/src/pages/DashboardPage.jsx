import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  BarChart3,
  CloudSun,
  FlaskConical,
  History,
  Leaf,
  Sprout,
  TrendingUp,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/lib/api";

const FEATURE_TILES = [
  {
    to: "/disease",
    key: "diseaseDetect",
    desc: "Scan leaf photo + Grad-CAM + treatment",
    icon: Leaf,
    color: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300",
  },
  {
    to: "/crop",
    key: "cropRecommend",
    desc: "Top-3 crops from NPK & climate",
    icon: Sprout,
    color: "bg-lime-500/15 text-lime-700 dark:text-lime-300",
  },
  {
    to: "/fertilizer",
    key: "fertilizer",
    desc: "Dosage & soil nutrient guidance",
    icon: FlaskConical,
    color: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  },
  {
    to: "/yield",
    key: "yieldPredict",
    desc: "Expected harvest & production",
    icon: BarChart3,
    color: "bg-teal-500/15 text-teal-700 dark:text-teal-300",
  },
  {
    to: "/weather",
    key: "weather",
    desc: "7-day forecast & spray advisories",
    icon: CloudSun,
    color: "bg-sky-500/15 text-sky-700 dark:text-sky-300",
  },
  {
    to: "/market",
    key: "market",
    desc: "Mandi modal prices & trend charts",
    icon: TrendingUp,
    color: "bg-orange-500/15 text-orange-700 dark:text-orange-300",
  },
];

export function DashboardPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const [weatherPreview, setWeatherPreview] = useState(null);
  const [marketPreview, setMarketPreview] = useState(null);
  const [history, setHistory] = useState([]);

  useEffect(() => {
    const city = user?.district || user?.state || "Mandya";
    api.get("/weather", { params: { city } }).then((r) => setWeatherPreview(r.data)).catch(() => {});
    api.get("/market", { params: { crop: "Tomato", state: user?.state || "Karnataka" } }).then((r) => setMarketPreview(r.data)).catch(() => {});
    api.get("/auth/history", { params: { limit: 6 } }).then((r) => setHistory(r.data)).catch(() => {});
  }, [user]);

  return (
    <main className="mx-auto max-w-6xl space-y-6 px-4 py-6 pb-24 md:pb-10">
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <motion.section
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-3xl bg-gradient-to-br from-primary to-emerald-700 p-6 text-primary-foreground shadow-md lg:col-span-2"
        >
          <p className="text-sm font-medium opacity-90">{t("welcome")},</p>
          <h1 className="mt-1 text-2xl font-extrabold sm:text-3xl">
            {user?.full_name}
          </h1>
          <p className="mt-2 text-sm opacity-90">
            {[user?.district, user?.state].filter(Boolean).join(", ") || t("tagline")}
          </p>
          {marketPreview?.records?.[0] && (
            <div className="mt-4 inline-flex flex-wrap items-center gap-2 rounded-2xl bg-black/20 px-3.5 py-2 text-xs font-medium backdrop-blur-sm">
              <TrendingUp className="h-4 w-4" aria-hidden="true" />
              <span>
                Mandi Ticker: {marketPreview.crop} @ ₹{marketPreview.records[0].modal_price}/qtl ({marketPreview.records[0].market})
              </span>
            </div>
          )}
        </motion.section>

        <Link to="/weather" className="block">
          <Card className="h-full border-sky-500/30 bg-sky-500/5 transition-shadow hover:shadow-md">
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2 text-base">
                  <CloudSun className="h-5 w-5 text-sky-600" aria-hidden="true" />
                  {t("weather")}
                </CardTitle>
                <Badge variant="neutral">7-Day</Badge>
              </div>
              {weatherPreview ? (
                <div className="pt-2">
                  <p className="text-3xl font-extrabold">
                    {weatherPreview.current.temp_c}°C
                  </p>
                  <p className="text-sm text-muted-foreground capitalize">
                    {weatherPreview.location} · {weatherPreview.current.condition}
                  </p>
                  {weatherPreview.advisories?.[0] && (
                    <p className="mt-2 text-xs font-semibold text-primary">
                      {weatherPreview.advisories[0]}
                    </p>
                  )}
                </div>
              ) : (
                <CardDescription className="pt-2">
                  Tap to view 7-day forecast & spray advisories.
                </CardDescription>
              )}
            </CardHeader>
          </Card>
        </Link>
      </div>

      <section aria-label="Features" className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURE_TILES.map((tile, idx) => {
          const Icon = tile.icon;
          return (
            <motion.div
              key={tile.key}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: idx * 0.04 }}
            >
              <Link to={tile.to} className="block h-full">
                <Card className="h-full transition-all hover:-translate-y-0.5 hover:border-primary/40 hover:shadow-md">
                  <CardHeader>
                    <div
                      className={`mb-2 flex h-12 w-12 items-center justify-center rounded-2xl ${tile.color}`}
                    >
                      <Icon className="h-6 w-6" aria-hidden="true" />
                    </div>
                    <CardTitle>{t(tile.key)}</CardTitle>
                    <CardDescription>{tile.desc}</CardDescription>
                  </CardHeader>
                </Card>
              </Link>
            </motion.div>
          );
        })}
      </section>

      {history.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <History className="h-5 w-5 text-primary" aria-hidden="true" />
              Recent Activity
            </CardTitle>
            <CardDescription>Saved predictions from your account</CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {history.map((item) => (
              <div key={item.id} className="rounded-xl border bg-muted/40 p-3 text-sm">
                <div className="flex items-center justify-between">
                  <Badge className="capitalize">{item.feature_type}</Badge>
                  {item.confidence != null && (
                    <span className="text-xs font-semibold text-muted-foreground">
                      {Math.round(item.confidence * 100)}%
                    </span>
                  )}
                </div>
                <p className="mt-1.5 truncate font-medium">
                  {item.feature_type === "crop" &&
                    `Top: ${item.result_payload?.top_crops?.[0]?.crop || "-"}`}
                  {item.feature_type === "fertilizer" &&
                    `Use: ${item.result_payload?.recommended_fertilizer || "-"}`}
                  {item.feature_type === "yield" &&
                    `Est: ${item.result_payload?.predicted_yield_per_hectare || "-"} t/ha`}
                  {item.feature_type === "disease" &&
                    `${item.result_payload?.top_predictions?.[0]?.display_name || "Leaf Scan"}`}
                </p>
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </main>
  );
}
