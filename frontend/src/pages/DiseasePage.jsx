import { useRef, useState } from "react";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  Eye,
  FlaskConical,
  Leaf,
  ShieldCheck,
  Sparkles,
  Upload,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useToast } from "@/components/ui/toast";
import { api } from "@/lib/api";

export function DiseasePage() {
  const { i18n } = useTranslation();
  const { showToast } = useToast();
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);

  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [dragActive, setDragActive] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [showGradCam, setShowGradCam] = useState(true);

  const selectFile = (picked) => {
    if (!picked) return;
    if (!picked.type.startsWith("image/")) {
      showToast({
        title: "Invalid file",
        description: "Please select a JPG, PNG, or WEBP photo of a leaf.",
      });
      return;
    }
    setFile(picked);
    setPreviewUrl(URL.createObjectURL(picked));
    setResult(null);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    const dropped = e.dataTransfer.files?.[0];
    selectFile(dropped);
  };

  const handleAnalyze = async () => {
    if (!file) return;
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("language", i18n.language || "en");
      const res = await api.post("/disease/predict", formData, {
        timeout: 90000,
      });
      setResult(res.data);
      setShowGradCam(true);
    } catch (err) {
      showToast({
        title: "Analysis failed",
        description:
          err?.response?.data?.detail ||
          err?.message ||
          "Could not analyze this leaf image.",
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="mx-auto max-w-5xl space-y-6 px-4 py-6 pb-24 md:pb-10">
      <div className="flex items-center gap-3">
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/15 text-primary">
          <Leaf className="h-6 w-6" aria-hidden="true" />
        </div>
        <div>
          <h1 className="text-2xl font-extrabold sm:text-3xl">
            Plant Disease Detection
          </h1>
          <p className="text-sm text-muted-foreground">
            Upload or snap a leaf photo for AI diagnosis, Grad-CAM leaf focus, and treatment steps.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Upload Leaf Photo</CardTitle>
            <CardDescription>
              Use clear daylight and fill the frame with the affected leaf.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  fileInputRef.current?.click();
                }
              }}
              aria-label="Drag and drop leaf photo or click to browse"
              className={`relative flex min-h-[260px] cursor-pointer flex-col items-center justify-center overflow-hidden rounded-2xl border-2 border-dashed p-4 text-center transition-colors ${
                dragActive
                  ? "border-primary bg-primary/10"
                  : "border-border bg-muted/40 hover:border-primary/60"
              }`}
            >
              {previewUrl ? (
                <div className="relative w-full max-w-[300px]">
                  <img
                    src={
                      result?.gradcam_overlay && showGradCam
                        ? result.gradcam_overlay
                        : previewUrl
                    }
                    alt={
                      result?.gradcam_overlay && showGradCam
                        ? "Grad-CAM leaf disease heatmap overlay"
                        : "Uploaded leaf preview"
                    }
                    className="mx-auto max-h-64 w-full rounded-xl object-contain shadow-sm"
                  />
                  {loading && (
                    <motion.div
                      initial={{ top: "0%" }}
                      animate={{ top: ["0%", "92%", "0%"] }}
                      transition={{ duration: 1.8, repeat: Infinity, ease: "easeInOut" }}
                      className="absolute left-0 right-0 h-1 bg-primary shadow-[0_0_12px_2px_rgba(22,163,74,0.8)]"
                    />
                  )}
                </div>
              ) : (
                <div className="space-y-2">
                  <Upload className="mx-auto h-10 w-10 text-primary" aria-hidden="true" />
                  <p className="text-base font-semibold">
                    Drop leaf image here or tap to choose
                  </p>
                  <p className="text-xs text-muted-foreground">
                    JPG, PNG, WEBP up to 10 MB
                  </p>
                </div>
              )}
            </div>

            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) => selectFile(e.target.files?.[0])}
            />
            <input
              ref={cameraInputRef}
              type="file"
              accept="image/*"
              capture="environment"
              className="hidden"
              onChange={(e) => selectFile(e.target.files?.[0])}
            />

            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant="outline"
                className="flex-1"
                onClick={() => fileInputRef.current?.click()}
              >
                <Upload className="h-4 w-4" /> Choose File
              </Button>
              <Button
                type="button"
                variant="secondary"
                className="flex-1"
                onClick={() => cameraInputRef.current?.click()}
              >
                <Camera className="h-4 w-4" /> Take Photo
              </Button>
            </div>

            {result?.gradcam_overlay && (
              <Button
                type="button"
                variant="outline"
                className="w-full"
                onClick={() => setShowGradCam((prev) => !prev)}
              >
                <Eye className="h-4 w-4" />
                {showGradCam ? "Show Original Leaf Photo" : "Show Grad-CAM Leaf Focus"}
              </Button>
            )}

            <Button
              type="button"
              size="lg"
              className="w-full"
              disabled={!file || loading}
              onClick={handleAnalyze}
            >
              <Sparkles className="h-5 w-5" />
              {loading ? "Scanning leaf..." : "Analyze Leaf Health"}
            </Button>
          </CardContent>
        </Card>

        <div className="space-y-4">
          {loading && (
            <Card>
              <CardHeader>
                <Skeleton className="h-6 w-48" />
                <Skeleton className="h-4 w-64" />
              </CardHeader>
              <CardContent className="space-y-3">
                <Skeleton className="h-12 w-full" />
                <Skeleton className="h-24 w-full" />
                <Skeleton className="h-24 w-full" />
              </CardContent>
            </Card>
          )}

          {!loading && !result && (
            <Card className="border-dashed">
              <CardHeader>
                <CardTitle>Diagnosis & Treatment</CardTitle>
                <CardDescription>
                  Upload a photo to see top-3 disease probabilities, Grad-CAM attention heatmap, organic & chemical treatment steps, and prevention tips.
                </CardDescription>
              </CardHeader>
            </Card>
          )}

          {!loading && result && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-4"
            >
              <Card className={result.uncertain ? "border-amber-500/50" : "border-primary/40"}>
                <CardHeader>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <CardTitle className="flex items-center gap-2 text-xl">
                      {result.uncertain ? (
                        <AlertTriangle className="h-6 w-6 text-amber-500" />
                      ) : (
                        <CheckCircle2 className="h-6 w-6 text-primary" />
                      )}
                      {result.uncertain
                        ? "Low Confidence Result"
                        : result.details?.name}
                    </CardTitle>
                    {result.details?.severity && (
                      <Badge
                        variant={
                          result.details.severity.toLowerCase().includes("high")
                            ? "danger"
                            : result.details.severity.toLowerCase().includes("none")
                            ? "default"
                            : "warning"
                        }
                      >
                        Severity: {result.details.severity}
                      </Badge>
                    )}
                  </div>
                  <CardDescription className="text-base font-medium text-foreground/90">
                    {result.message}
                  </CardDescription>
                </CardHeader>

                <CardContent className="space-y-4">
                  <div className="space-y-2.5">
                    <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                      Top 3 Predictions
                    </p>
                    {result.top_predictions.map((pred, idx) => {
                      const pct = Math.round(pred.confidence * 100);
                      return (
                        <div key={pred.class_name} className="space-y-1">
                          <div className="flex justify-between text-sm font-medium">
                            <span>
                              {idx + 1}. {pred.display_name}
                            </span>
                            <span className="font-bold">{pct}%</span>
                          </div>
                          <div className="h-2.5 w-full overflow-hidden rounded-full bg-muted">
                            <motion.div
                              initial={{ width: 0 }}
                              animate={{ width: `${pct}%` }}
                              transition={{ duration: 0.5 }}
                              className={`h-full rounded-full ${
                                idx === 0 ? "bg-primary" : "bg-primary/50"
                              }`}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>

                  {result.details && (
                    <div className="space-y-3 border-t pt-4 text-sm">
                      <div>
                        <p className="font-bold text-foreground">Causes</p>
                        <p className="mt-0.5 text-muted-foreground">{result.details.causes}</p>
                      </div>

                      <div className="rounded-xl bg-emerald-500/10 p-3">
                        <p className="flex items-center gap-1.5 font-bold text-emerald-800 dark:text-emerald-300">
                          <Leaf className="h-4 w-4" /> Organic Treatment
                        </p>
                        <ul className="mt-1 list-disc space-y-1 pl-5">
                          {result.details.organic_treatment.map((step, i) => (
                            <li key={i}>{step}</li>
                          ))}
                        </ul>
                      </div>

                      <div className="rounded-xl bg-amber-500/10 p-3">
                        <p className="flex items-center gap-1.5 font-bold text-amber-800 dark:text-amber-300">
                          <FlaskConical className="h-4 w-4" /> Chemical Treatment
                        </p>
                        <ul className="mt-1 list-disc space-y-1 pl-5">
                          {result.details.chemical_treatment.map((step, i) => (
                            <li key={i}>{step}</li>
                          ))}
                        </ul>
                      </div>

                      <div className="rounded-xl bg-muted p-3">
                        <p className="flex items-center gap-1.5 font-bold">
                          <ShieldCheck className="h-4 w-4 text-primary" /> Prevention Tips
                        </p>
                        <ul className="mt-1 list-disc space-y-1 pl-5">
                          {result.details.prevention_tips.map((tip, i) => (
                            <li key={i}>{tip}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            </motion.div>
          )}
        </div>
      </div>
    </main>
  );
}
