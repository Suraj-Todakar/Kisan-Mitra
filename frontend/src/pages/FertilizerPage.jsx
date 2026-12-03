import { useState } from "react";
import { motion } from "framer-motion";
import { FlaskConical } from "lucide-react";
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

const SOILS = ["Loamy", "Sandy", "Clayey", "Black", "Red"];
const CROPS = ["Wheat", "Paddy", "Maize", "Cotton", "Sugarcane", "Millets", "Pulses", "Ground Nuts", "Oil seeds", "Barley"];

export function FertilizerPage() {
  const { showToast } = useToast();
  const [form, setForm] = useState({
    crop: "Wheat",
    soil_type: "Loamy",
    nitrogen: 15,
    phosphorous: 42,
    potassium: 35,
    moisture: 42,
  });
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post("/fertilizer/suggest", {
        ...form,
        nitrogen: Number(form.nitrogen),
        phosphorous: Number(form.phosphorous),
        potassium: Number(form.potassium),
        moisture: Number(form.moisture),
      });
      setResult(res.data);
    } catch (err) {
      showToast({
        title: "Fertilizer suggestion failed",
        description: err?.response?.data?.detail || "Please check your inputs.",
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="mx-auto max-w-5xl space-y-6 px-4 py-6 pb-24 md:pb-10">
      <div className="flex items-center gap-3">
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-500/15 text-amber-700 dark:text-amber-300">
          <FlaskConical className="h-6 w-6" aria-hidden="true" />
        </div>
        <div>
          <h1 className="text-2xl font-extrabold sm:text-3xl">Fertilizer Guide</h1>
          <p className="text-sm text-muted-foreground">
            Get tailored fertilizer type, dosage per hectare, and application tips.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Crop & Soil Nutrient Levels</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="grid grid-cols-2 gap-3">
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
                <label className="mb-1 block text-sm font-medium">Soil Type</label>
                <select
                  value={form.soil_type}
                  onChange={(e) => setForm({ ...form, soil_type: e.target.value })}
                  className="h-11 w-full rounded-xl border border-input bg-background px-3 text-base"
                >
                  {SOILS.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              {[
                ["nitrogen", "Nitrogen (N)"],
                ["phosphorous", "Phosphorus (P)"],
                ["potassium", "Potassium (K)"],
                ["moisture", "Soil Moisture (%)"],
              ].map(([key, label]) => (
                <div key={key}>
                  <label className="mb-1 block text-sm font-medium">{label}</label>
                  <Input
                    type="number"
                    required
                    min={0}
                    max={300}
                    value={form[key]}
                    onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                  />
                </div>
              ))}
              <div className="col-span-2 pt-2">
                <Button type="submit" size="lg" className="w-full" disabled={loading}>
                  {loading ? "Analyzing soil..." : "Suggest Fertilizer"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        {result && (
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
            <Card className="border-primary/40">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardTitle className="text-2xl text-primary">
                    {result.recommended_fertilizer}
                  </CardTitle>
                  <Badge>{Math.round(result.confidence * 100)}% confidence</Badge>
                </div>
                <CardDescription className="text-base font-semibold text-foreground">
                  Dosage: {result.quantity_per_hectare}
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                <div>
                  <p className="font-bold">Application Tips</p>
                  <ul className="mt-1 list-disc space-y-1 pl-5 text-muted-foreground">
                    {result.application_tips.map((tip, idx) => (
                      <li key={idx}>{tip}</li>
                    ))}
                  </ul>
                </div>
                {result.alternatives?.length > 0 && (
                  <div className="border-t pt-3">
                    <p className="font-bold">Alternative Options</p>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {result.alternatives.map((alt) => (
                        <Badge key={alt.fertilizer} variant="neutral">
                          {alt.fertilizer} ({Math.round(alt.confidence * 100)}%)
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        )}
      </div>
    </main>
  );
}
