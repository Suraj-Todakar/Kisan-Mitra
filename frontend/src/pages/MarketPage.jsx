import { useEffect, useState } from "react";
import { TrendingUp } from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";

export function MarketPage() {
  const [crop, setCrop] = useState("Tomato");
  const [state, setState] = useState("Karnataka");
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState(null);

  const fetchMarket = async (c, s) => {
    setLoading(true);
    try {
      const res = await api.get("/market", { params: { crop: c, state: s } });
      setData(res.data);
    } catch {
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMarket(crop, state);
  }, []);

  return (
    <main className="mx-auto max-w-5xl space-y-6 px-4 py-6 pb-24 md:pb-10">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-orange-500/15 text-orange-700 dark:text-orange-300">
            <TrendingUp className="h-6 w-6" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-2xl font-extrabold sm:text-3xl">Mandi Market Prices</h1>
            <p className="text-sm text-muted-foreground">
              Compare modal prices across mandis and track 7-day price trends.
            </p>
          </div>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            fetchMarket(crop, state);
          }}
          className="flex flex-wrap gap-2"
        >
          <Input
            value={crop}
            onChange={(e) => setCrop(e.target.value)}
            placeholder="Crop (e.g. Tomato)"
            className="w-36"
          />
          <Input
            value={state}
            onChange={(e) => setState(e.target.value)}
            placeholder="State (e.g. Karnataka)"
            className="w-40"
          />
          <Button type="submit">Update</Button>
        </form>
      </div>

      {loading && <Skeleton className="h-64 w-full" />}

      {!loading && data && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>
                  {data.crop} Price Trend ({data.state})
                </CardTitle>
                <Badge variant="neutral">{data.source}</Badge>
              </div>
              <CardDescription>Modal price (INR per quintal)</CardDescription>
            </CardHeader>
            <CardContent className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.trend}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="modal_price"
                    stroke="#15803d"
                    strokeWidth={3}
                    dot={{ r: 4 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {data.records.map((rec, i) => (
              <Card key={`${rec.market}-${i}`}>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base">{rec.market}</CardTitle>
                  <CardDescription>
                    {rec.district}, {rec.state}
                  </CardDescription>
                </CardHeader>
                <CardContent className="text-sm">
                  <p className="text-xl font-extrabold text-primary">
                    ₹{rec.modal_price}/qtl
                  </p>
                  <p className="text-xs text-muted-foreground">
                    Min ₹{rec.min_price} · Max ₹{rec.max_price}
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}

      {!loading && !data && (
        <Card>
          <CardHeader>
            <CardTitle>Mandi Endpoint Pending</CardTitle>
            <CardDescription>
              Market prices and trend charts activate automatically once Phase 5 backend routes are added.
            </CardDescription>
          </CardHeader>
        </Card>
      )}
    </main>
  );
}
