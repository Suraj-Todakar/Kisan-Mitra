import { useState } from "react";
import { motion } from "framer-motion";
import { BarChart3 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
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
import { useToast } from "@/components/ui/toast";
import { api } from "@/lib/api";

const STATES = ["Karnataka", "Punjab", "Maharashtra", "Uttar Pradesh", "Tamil Nadu", "Andhra Pradesh"];
const CROPS = ["Rice", "Wheat", "Maize", "Sugarcane", "Cotton(lint)", "Soyabean", "Potato", "Groundnut"];
const SEASONS = ["Kharif", "Rabi", "Whole Year", "Summer"];

export function YieldPage() {
  const { showToast } = useToast();
  const [form, setForm] = useState({
    state: "Karnataka",
    district: "Mandya",
    crop: "Rice",
    season: "Kharif",
    area: 2.5,
  });
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post("/yield/predict", {
        ...form,
        area: Number(form.area),
      });
      setResult(res.data);
    } catch (err) {
      showToast({
        title: "Yield prediction failed",
        description: err?.response?.data?.detail || "Please verify area and crop inputs.",
      });
    } finally {
      setLoading(false);
    }
  };

  const chartData = result
    ? [
        { name: "Yield / ha", value: result.predicted_yield_per_hectare },
        { name: "Total Prod (t)", value: result.total_expected_production },
      ]
    : [];

  return (
    <main className="mx-auto max-w-5xl space-y-6 px-4 py-6 pb-24 md:pb-10">
      <div className="flex items-center gap-3">
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-teal-500/15 text-teal-700 dark:text-teal-300">
          <BarChart3 className="h-6 w-6" aria-hidden="true" />
        </div>
        <div>
          <h1 className="text-2xl font-extrabold sm:text-3xl">Crop Yield Forecast</h1>
          <p className="text-sm text-muted-foreground">
            Estimate expected harvest yield per hectare and total production.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Farm & Season Details</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-sm font-medium">State</label>
                <select
                  value={form.state}
                  onChange={(e) => setForm({ ...form, state: e.target.value })}
                  className="h-11 w-full rounded-xl border border-input bg-background px-3 text-base"
                >
                  {STATES.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium">District</label>
                <Input
                  required
                  value={form.district}
                  onChange={(e) => setForm({ ...form, district: e.target.value })}
                />
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium">Crop</label>
                <select
                  value={form.crop}
                  onChange={(e) => setForm({ ...form, crop: e.target.value })}
                  className="h-11 w-full rounded-xl border border-input bg-background px-3 text-base"
                >
                  {CROPS.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium">Season</label>
                <select
                  value={form.season}
                  onChange={(e) => setForm({ ...form, season: e.target.value })}
                  className="h-11 w-full rounded-xl border border-input bg-background px-3 text-base"
                >
                  {SEASONS.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div className="col-span-2">
                <label className="mb-1 block text-sm font-medium">Farm Area (hectares)</label>
                <Input
                  type="number"
                  required
                  min={0.1}
                  step="0.1"
                  value={form.area}
                  onChange={(e) => setForm({ ...form, area: e.target.value })}
                />
              </div>
              <div className="col-span-2 pt-2">
                <Button type="submit" size="lg" className="w-full" disabled={loading}>
                  {loading ? "Forecasting yield..." : "Predict Yield"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        {result && (
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
            <Card className="border-primary/40">
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <CardTitle>Expected Harvest</CardTitle>
                  {result.model_metrics?.r2 !== undefined && (
                    <Badge>
                      R²: {result.model_metrics.r2} · MAE: {result.model_metrics.mae}
                    </Badge>
                  )}
                </div>
                <CardDescription>
                  Gradient Boosting regression forecast for {form.area} ha
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-2xl bg-primary/10 p-4">
                    <p className="text-xs font-semibold text-muted-foreground">Yield / Hectare</p>
                    <p className="mt-1 text-2xl font-extrabold text-primary">
                      {result.predicted_yield_per_hectare} t/ha
                    </p>
                  </div>
                  <div className="rounded-2xl bg-secondary p-4">
                    <p className="text-xs font-semibold text-muted-foreground">Total Production</p>
                    <p className="mt-1 text-2xl font-extrabold">
                      {result.total_expected_production} {result.unit}
                    </p>
                  </div>
                </div>

                <div className="h-52 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                      <XAxis dataKey="name" />
                      <YAxis />
                      <Tooltip />
                      <Bar dataKey="value" fill="#15803d" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        )}
      </div>
    </main>
  );
}
