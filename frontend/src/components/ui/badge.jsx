import { cn } from "@/lib/utils";

const VARIANTS = {
  default: "bg-primary/15 text-primary border-primary/20",
  warning: "bg-amber-500/15 text-amber-800 dark:text-amber-300 border-amber-500/30",
  danger: "bg-destructive/15 text-destructive border-destructive/30",
  neutral: "bg-muted text-muted-foreground border-border",
};

export function Badge({ className, variant = "default", ...props }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold",
        VARIANTS[variant] || VARIANTS.default,
        className
      )}
      {...props}
    />
  );
}
