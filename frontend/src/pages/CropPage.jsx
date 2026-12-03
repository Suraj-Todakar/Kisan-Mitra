import { useState } from "react";
import { motion } from "framer-motion";
import { Sprout } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useToast } from "@/components/ui/toast";
import { api } from "@/lib/api";

const PRESETS = [
  { label: "Monsoon Rice", values: { N: 82, P: 46, K: 41, ph: 6.4, temperature: 24.5, humidity: 82, rainfall: 230 } },
  { label: "Black Cotton", values: { N: 118, P: 45, K: 21, ph: 6.9, temperature: 25.0, humidity: 78, rainfall: 82 } },
  { label: "Dry Pulse (Chickpea)", values: { N: 40, P: 68, K: 80, ph: 7.2, temperature: 19.5, humidity: 18, rainfall: 78 } },
];

export function CropPage() {
  const { showToast } = useToast();
  const [form, setForm] = useState(PRESETS[0].values);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post("/crop/recommend", {
        N: Number(form.N),
        P: Number(form.P),
        K: Number(form.K),
        ph: Number(form.ph),
        temperature: Number(form.temperature),
        humidity: Number(form.humidity),
        rainfall: Number(form.rainfall),
      });
      setResult(res.data);
    } catch (err) {
      showToast({
        title: "Crop recommendation failed",
        description: err?.response?.data?.detail || "Please check soil input ranges.",
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="mx-auto max-w-5xl space-y-6 px-4 py-6 pb-24 md:pb-10">
      <div className="flex items-center gap-3">
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-lime-500/15 text-lime-700 dark:text-lime-300">
          <Sprout className="h-6 w-6" aria-hidden="true" />
        </div>
        <div>
          <h1 className="text-2xl font-extrabold sm:text-3xl">Crop Recommendation</h1>
          <p className="text-sm text-muted-foreground">
            Enter soil NPK, pH, and local weather to get the top 3 suitable crops.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Soil & Weather Parameters</CardTitle>
            <div className="flex flex-wrap gap-2 pt-2">
              {PRESETS.map((p) => (
                <Button
                  key={p.label}
                  type="button"
                  size="sm"
                  variant="secondary"
                  onClick={() => setForm(p.values)}
                >
                  {p.label}
                </Button>
              ))}
            </div>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="grid grid-cols-2 gap-3">
              {[
                ["N", "Nitrogen (N)", 0, 300, "1"],
                ["P", "Phosphorus (P)", 0, 300, "1"],
                ["K", "Potassium (K)", 0, 350, "1"],
                ["ph", "Soil pH", 3, 10, "0.1"],
                ["temperature", "Temp (°C)", -5, 60, "0.1"],
                ["humidity", "Humidity (%)", 0, 100, "0.5"],
                ["rainfall", "Rainfall (mm)", 0, 1000, "1"],
              ].map(([key, label, min, max, step]) => (
                <div key={key} className={key === "rainfall" ? "col-span-2" : ""}>
                  <label className="mb-1 block text-sm font-medium">{label}</label>
                  <Input
                    type="number"
                    required
                    min={min}
                    max={max}
                    step={step}
                    value={form[key]}
                    onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                  />
                </div>
              ))}
              <div className="col-span-2 pt-2">
                <Button type="submit" size="lg" className="w-full" disabled={loading}>
                  {loading ? "Calculating best crops..." : "Recommend Top 3 Crops"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        <div className="space-y-4">
          {loading && (
            <Card>
              <CardContent className="space-y-3 pt-6">
                <Skeleton className="h-16 w-full" />
                <Skeleton className="h-16 w-full" />
                <Skeleton className="h-16 w-full" />
              </CardContent>
            </Card>
          )}

          {!loading && result && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-3"
            >
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-bold">Top Recommended Crops</h2>
                <Badge>{result.model_type}</Badge>
              </div>
              {result.top_crops.map((item, idx) => {
                const pct = Math.round(item.confidence * 100);
                return (
                  <Card key={item.crop} className={idx === 0 ? "border-primary/50" : ""}>
                    <CardHeader className="pb-2">
                      <div className="flex items-center justify-between">
                        <CardTitle className="capitalize">
                          #{idx + 1} {item.crop}
                        </CardTitle>
                        <Badge variant={idx === 0 ? "default" : "neutral"}>{pct}% match</Badge>
                      </div>
                      <CardDescription>{item.season_note}</CardDescription>
                    </CardHeader>
                    <CardContent>
                      <div className="h-2.5 w-full overflow-hidden rounded-full bg-muted">
                        <div className="h-full rounded-full bg-primary" style={{ width: `${pct}%` }} />
                      </div>
                    </CardContent>
                  </Card>
                );
              })}
            </motion.div>
          )}
        </div>
      </div>
    </main>
  );
}
