"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Loader2,
  RefreshCw,
  FileText,
  ScanSearch,
  Flag,
  Library,
  ArrowRight,
} from "lucide-react";
import { PageHeader, EmptyState } from "@/components/app-shell";
import { SimilarityBadge } from "@/components/score";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/lib/auth-context";
import { analysisApi, type DashboardStats } from "@/lib/api";

export default function DashboardPage() {
  const { token, user } = useAuth();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(
    async (mode: "initial" | "refresh" = "initial") => {
      if (!token) return;
      if (mode === "refresh") setRefreshing(true);
      else setLoading(true);
      setError(null);
      try {
        const data = await analysisApi.dashboard(token);
        setStats(data);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "The dashboard could not be loaded. Try again.",
        );
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [token],
  );

  useEffect(() => {
    load();
  }, [load]);

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-9 w-56" />
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-28 rounded-2xl" />
          ))}
        </div>
        <Skeleton className="h-72 rounded-2xl" />
      </div>
    );
  }

  const cards = [
    {
      label: "Documents",
      value: stats?.total_documents ?? 0,
      Icon: FileText,
    },
    {
      label: "Analyses",
      value: stats?.total_analyses ?? 0,
      Icon: ScanSearch,
    },
    {
      label: "Average similarity",
      value: `${(stats?.average_similarity ?? 0).toFixed(1)}%`,
      Icon: ArrowRight,
    },
    {
      label: "Flagged (≥25%)",
      value: stats?.flagged_analyses ?? 0,
      Icon: Flag,
    },
  ];

  return (
    <div className="space-y-8">
      <PageHeader
        title={`Welcome back, ${user?.full_name?.split(" ")[0] ?? "there"}`}
        description="Similarity checks across the documents you have uploaded."
        action={
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => load("refresh")}
              disabled={refreshing}
            >
              <RefreshCw className={refreshing ? "animate-spin" : undefined} />
              Refresh
            </Button>
            <Button asChild size="sm">
              <Link href="/upload">New analysis</Link>
            </Button>
          </div>
        }
      />

      {error && (
        <p
          role="alert"
          className="rounded-xl border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive"
        >
          {error}
        </p>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((card) => (
          <Card key={card.label} className="p-5">
            <div className="flex items-center justify-between">
              <p className="text-sm text-muted-foreground">{card.label}</p>
              <card.Icon className="h-4 w-4 text-muted-foreground" />
            </div>
            <p className="mt-3 text-3xl font-bold tabular-nums text-navy dark:text-foreground">
              {card.value}
            </p>
          </Card>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="p-5 lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-semibold text-foreground">Recent analyses</h2>
            <Button asChild variant="ghost" size="sm">
              <Link href="/history">View all</Link>
            </Button>
          </div>

          {stats?.recent_analyses?.length ? (
            <ul className="divide-y divide-border">
              {stats.recent_analyses.map((analysis) => (
                <li
                  key={analysis.public_id}
                  className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="min-w-0">
                    <Link
                      href={`/analysis/${analysis.public_id}`}
                      className="block truncate text-sm font-medium text-foreground hover:text-primary"
                    >
                      {analysis.document_name}
                    </Link>
                    <p className="text-xs text-muted-foreground">
                      {new Date(analysis.created_at).toLocaleString()}
                    </p>
                  </div>
                  {analysis.status === "completed" ? (
                    <SimilarityBadge value={analysis.overall_similarity} />
                  ) : (
                    <span className="text-xs text-muted-foreground">
                      {analysis.status}
                    </span>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState
              icon={ScanSearch}
              title="No analyses yet"
              description="Upload a submission to run your first similarity check."
              action={
                <Button asChild size="sm">
                  <Link href="/upload">Upload a document</Link>
                </Button>
              }
            />
          )}
        </Card>

        <Card className="flex flex-col justify-between p-5">
          <div>
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Library className="h-4 w-4" />
              Reference corpus
            </div>
            <p className="mt-3 text-3xl font-bold tabular-nums text-navy dark:text-foreground">
              {stats?.corpus_size ?? 0}
            </p>
            <p className="mt-1 text-sm text-muted-foreground">
              documents are available for comparison.
            </p>
          </div>
          <Button asChild variant="outline" size="sm" className="mt-6 w-full">
            <Link href="/corpus">Manage corpus</Link>
          </Button>
        </Card>
      </div>
    </div>
  );
}
