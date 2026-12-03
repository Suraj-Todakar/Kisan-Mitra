import { useEffect, useState } from "react";
import { CloudRain, CloudSun, Droplets, Search, Wind } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/lib/api";

export function WeatherPage() {
  const { user } = useAuth();
  const [city, setCity] = useState(user?.district || user?.state || "Mandya");
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState(null);

  const fetchWeather = async (targetCity) => {
    setLoading(true);
    try {
      const res = await api.get("/weather", { params: { city: targetCity } });
      setData(res.data);
    } catch {
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchWeather(city);
  }, []);

  return (
    <main className="mx-auto max-w-5xl space-y-6 px-4 py-6 pb-24 md:pb-10">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-500/15 text-sky-700 dark:text-sky-300">
            <CloudSun className="h-6 w-6" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-2xl font-extrabold sm:text-3xl">7-Day Farm Weather</h1>
            <p className="text-sm text-muted-foreground">
              Daily weather forecast and spray/irrigation advisories.
            </p>
          </div>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            fetchWeather(city);
          }}
          className="flex gap-2"
        >
          <Input
            value={city}
            onChange={(e) => setCity(e.target.value)}
            placeholder="District or city"
            className="w-44 sm:w-56"
          />
          <Button type="submit" size="icon" aria-label="Search weather">
            <Search className="h-4 w-4" />
          </Button>
        </form>
      </div>

      {loading && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((n) => (
            <Skeleton key={n} className="h-36 w-full" />
          ))}
        </div>
      )}

      {!loading && data && (
        <div className="space-y-6">
          <Card className="border-sky-500/30 bg-gradient-to-br from-sky-500/10 to-emerald-500/5">
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <CardTitle className="text-2xl">
                    {data.location} · {data.current.temp_c}°C
                  </CardTitle>
                  <CardDescription className="capitalize">
                    {data.current.condition}
                  </CardDescription>
                </div>
                <Badge variant="neutral">{data.source}</Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex flex-wrap gap-4 text-sm">
                <span className="flex items-center gap-1.5">
                  <Droplets className="h-4 w-4 text-sky-600" /> Humidity: {data.current.humidity}%
                </span>
                <span className="flex items-center gap-1.5">
                  <Wind className="h-4 w-4 text-sky-600" /> Wind: {data.current.wind_kph} km/h
                </span>
              </div>
              {data.advisories?.length > 0 && (
                <div className="rounded-xl bg-card/90 p-3 text-sm">
                  <p className="font-bold text-primary">Farming Advisories</p>
                  <ul className="mt-1 list-disc space-y-1 pl-5">
                    {data.advisories.map((adv, idx) => (
                      <li key={idx}>{adv}</li>
                    ))}
                  </ul>
                </div>
              )}
            </CardContent>
          </Card>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
            {data.forecast.map((day) => (
              <Card key={day.date} className="text-center">
                <CardHeader className="p-3 pb-1">
                  <CardTitle className="text-sm">{day.day_name}</CardTitle>
                  <CardDescription className="text-xs">{day.date}</CardDescription>
                </CardHeader>
                <CardContent className="space-y-1 p-3 pt-1 text-xs">
                  <CloudRain className="mx-auto h-6 w-6 text-sky-600" aria-hidden="true" />
                  <p className="text-base font-bold">
                    {day.temp_max_c}° / {day.temp_min_c}°
                  </p>
                  <p className="text-muted-foreground">Rain: {day.rain_chance_pct}%</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}

      {!loading && !data && (
        <Card>
          <CardHeader>
            <CardTitle>Weather Endpoint Pending</CardTitle>
            <CardDescription>
              Live weather forecasting connects automatically once Phase 5 backend routes are added.
            </CardDescription>
          </CardHeader>
        </Card>
      )}
    </main>
  );
}
