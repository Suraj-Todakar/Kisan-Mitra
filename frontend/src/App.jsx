import { useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { BottomNav } from "@/components/BottomNav";
import { ChatbotWidget } from "@/components/ChatbotWidget";
import { Navbar } from "@/components/Navbar";
import { ToastProvider } from "@/components/ui/toast";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { AuthPage } from "@/pages/AuthPage";
import { CropPage } from "@/pages/CropPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { DiseasePage } from "@/pages/DiseasePage";
import { FertilizerPage } from "@/pages/FertilizerPage";
import { MarketPage } from "@/pages/MarketPage";
import { WeatherPage } from "@/pages/WeatherPage";
import { YieldPage } from "@/pages/YieldPage";

function AppShell() {
  const { user, loading } = useAuth();
  const [dark, setDark] = useState(() => localStorage.getItem("km_dark") === "true");

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("km_dark", String(dark));
  }, [dark]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center text-lg font-semibold text-primary">
        Loading KisanMitra...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      <Navbar dark={dark} onToggleDark={() => setDark((prev) => !prev)} />
      {user ? (
        <>
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/disease" element={<DiseasePage />} />
            <Route path="/crop" element={<CropPage />} />
            <Route path="/fertilizer" element={<FertilizerPage />} />
            <Route path="/yield" element={<YieldPage />} />
            <Route path="/weather" element={<WeatherPage />} />
            <Route path="/market" element={<MarketPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
          <BottomNav />
          <ChatbotWidget />
        </>
      ) : (
        <Routes>
          <Route path="*" element={<AuthPage />} />
        </Routes>
      )}
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <AppShell />
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}
