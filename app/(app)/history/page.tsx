"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { toast } from "sonner";
import {
  Loader2,
  RefreshCw,
  ScanSearch,
  Trash2,
  ChevronRight,
} from "lucide-react";
import { PageHeader, EmptyState } from "@/components/app-shell";
import { SimilarityBadge } from "@/components/score";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { useAuth } from "@/lib/auth-context";
import { analysisApi, type Analysis } from "@/lib/api";

export default function HistoryPage() {
  const { token } = useAuth();
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const load = useCallback(
    async (mode: "initial" | "refresh" = "initial") => {
      if (!token) return;
      if (mode === "refresh") setRefreshing(true);
      else setLoading(true);
      setError(null);
      try {
        const data = await analysisApi.history(token, 100);
        setAnalyses(data.analyses);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "The history could not be loaded. Try again.",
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

  async function remove(publicId: string) {
    if (!token) return;
    try {
      await analysisApi.remove(token, publicId);
      setAnalyses((prev) => prev.filter((a) => a.public_id !== publicId));
      toast.success("Analysis deleted");
    } catch (err) {
      toast.error(
        err instanceof Error
          ? err.message
          : "The analysis could not be deleted.",
      );
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <div className="space-y-8">
      <PageHeader
        title="History"
        description="Every similarity check you have run, newest first."
        action={
          <Button
            variant="outline"
            size="sm"
            onClick={() => load("refresh")}
            disabled={refreshing}
          >
            <RefreshCw className={refreshing ? "animate-spin" : undefined} />
            Refresh
          </Button>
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

      {loading ? (
        <div className="space-y-2">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-20 rounded-2xl" />
          ))}
        </div>
      ) : analyses.length === 0 ? (
        <EmptyState
          icon={ScanSearch}
          title="No analyses yet"
          description="Run a similarity check to see it listed here."
          action={
            <Button asChild size="sm">
              <Link href="/upload">Upload a document</Link>
            </Button>
          }
        />
      ) : (
        <Card className="overflow-hidden">
          <ul className="divide-y divide-border">
            {analyses.map((analysis) => (
              <li
                key={analysis.public_id}
                className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="min-w-0">
                  <Link
                    href={`/analysis/${analysis.public_id}`}
                    className="block truncate text-sm font-semibold text-foreground hover:text-primary"
                  >
                    {analysis.document_name}
                  </Link>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    {new Date(analysis.created_at).toLocaleString()}
                    {analysis.comparison_document_name
                      ? ` · vs ${analysis.comparison_document_name}`
                      : ""}
                    {` · ${analysis.matched_passages} of ${analysis.total_passages} passages matched`}
                  </p>
                </div>

                <div className="flex items-center gap-3">
                  {analysis.status === "completed" ? (
                    <SimilarityBadge value={analysis.overall_similarity} />
                  ) : (
                    <span className="inline-flex items-center gap-1.5 text-xs text-muted-foreground">
                      {analysis.status === "failed" ? (
                        "Failed"
                      ) : (
                        <>
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                          {analysis.status}
                        </>
                      )}
                    </span>
                  )}

                  <AlertDialog>
                    <AlertDialogTrigger asChild>
                      <Button
                        variant="ghost"
                        size="icon-sm"
                        aria-label={`Delete analysis of ${analysis.document_name}`}
                        disabled={deletingId === analysis.public_id}
                      >
                        {deletingId === analysis.public_id ? (
                          <Loader2 className="animate-spin" />
                        ) : (
                          <Trash2 />
                        )}
                      </Button>
                    </AlertDialogTrigger>
                    <AlertDialogContent>
                      <AlertDialogHeader>
                        <AlertDialogTitle>Delete this analysis?</AlertDialogTitle>
                        <AlertDialogDescription>
                          The similarity report for “{analysis.document_name}” will
                          be removed. The uploaded document is kept.
                        </AlertDialogDescription>
                      </AlertDialogHeader>
                      <AlertDialogFooter>
                        <AlertDialogCancel>Cancel</AlertDialogCancel>
                        <AlertDialogAction
                          onClick={() => {
                            setDeletingId(analysis.public_id);
                            remove(analysis.public_id);
                          }}
                        >
                          Delete analysis
                        </AlertDialogAction>
                      </AlertDialogFooter>
                    </AlertDialogContent>
                  </AlertDialog>

                  <Button asChild variant="ghost" size="icon-sm">
                    <Link
                      href={`/analysis/${analysis.public_id}`}
                      aria-label={`Open analysis of ${analysis.document_name}`}
                    >
                      <ChevronRight />
                    </Link>
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
