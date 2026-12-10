"use client";

import { CheckCircle2, CircleAlert, TriangleAlert } from "lucide-react";
import { cn } from "@/lib/utils";

/** Severity bands used across the app for similarity scores. */
export function similarityLevel(value: number): "low" | "medium" | "high" {
  if (value >= 25) return "high";
  if (value >= 10) return "medium";
  return "low";
}

/** Severity bands for AI-authorship probability. */
export function aiLevel(value: number): "low" | "medium" | "high" {
  if (value >= 60) return "high";
  if (value >= 30) return "medium";
  return "low";
}

/**
 * The backend reports overall scores as percentages (0-100) but per-passage
 * and per-source maxima as fractions (0-1).  Normalise a fraction to a
 * percentage for display.
 */
export function asPercent(value: number): number {
  if (!Number.isFinite(value)) return 0;
  return value <= 1 ? value * 100 : value;
}

const LEVEL_STYLES: Record<
  "low" | "medium" | "high",
  { className: string; Icon: typeof CheckCircle2; label: string }
> = {
  low: {
    className: "border-success/40 bg-success/10 text-success",
    Icon: CheckCircle2,
    label: "Low overlap",
  },
  medium: {
    className: "border-warning/40 bg-warning/10 text-warning",
    Icon: TriangleAlert,
    label: "Moderate overlap",
  },
  high: {
    className: "border-destructive/40 bg-destructive/10 text-destructive",
    Icon: CircleAlert,
    label: "High overlap",
  },
};

export function SimilarityBadge({
  value,
  className,
}: {
  value: number;
  className?: string;
}) {
  const level = similarityLevel(value);
  const { className: levelClass, Icon, label } = LEVEL_STYLES[level];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-xs font-medium",
        levelClass,
        className,
      )}
    >
      <Icon className="h-3.5 w-3.5" />
      {value.toFixed(1)}% · {label}
    </span>
  );
}

/**
 * Donut gauge showing a percentage.  The value is expected to already be a
 * percentage (0-100).
 */
export function SimilarityGauge({
  value,
  size = 168,
  label = "similarity",
  tone = "similarity",
}: {
  value: number;
  size?: number;
  label?: string;
  tone?: "similarity" | "ai";
}) {
  const clamped = Math.max(0, Math.min(100, Number.isFinite(value) ? value : 0));
  const stroke = 14;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - clamped / 100);
  const level =
    tone === "ai" ? aiLevel(clamped) : similarityLevel(clamped);
  const ringColor =
    level === "high"
      ? "var(--destructive)"
      : level === "medium"
        ? "var(--warning)"
        : "var(--success)";

  return (
    <div
      className="relative"
      style={{ width: size, height: size }}
      role="img"
      aria-label={`${label} ${clamped.toFixed(1)} percent`}
    >
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          strokeWidth={stroke}
          className="stroke-muted"
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          strokeWidth={stroke}
          stroke={ringColor}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 600ms ease" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-bold tabular-nums text-navy dark:text-foreground">
          {clamped.toFixed(1)}%
        </span>
        <span className="text-xs text-muted-foreground">{label}</span>
      </div>
    </div>
  );
}
