"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { toast } from "sonner";
import {
  Download,
  Loader2,
  RefreshCw,
  BrainCircuit,
  ChevronLeft,
  Quote,
} from "lucide-react";
import { PageHeader } from "@/components/app-shell";
import { SimilarityGauge, asPercent } from "@/components/score";
import { HighlightedDocument } from "@/components/highlighted-document";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/lib/auth-context";
import {
  analysisApi,
  downloadReport,
  type AIDetectionResult,
  type Analysis,
  type HighlightsResponse,
} from "@/lib/api";

export default function AnalysisDetailPage() {
  const params = useParams<{ publicId: string }>();
  const publicId = params?.publicId;
  const { token } = useAuth();

  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [ai, setAi] = useState<AIDetectionResult | null>(null);
  const [highlights, setHighlights] = useState<HighlightsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [loadingAi, setLoadingAi] = useState(false);

  const load = useCallback(async () => {
    if (!token || !publicId) return;
    setLoading(true);
    setError(null);
    try {
      setAnalysis(await analysisApi.get(token, publicId));
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "The analysis could not be loaded.",
      );
    } finally {
      setLoading(false);
    }
  }, [token, publicId]);

  useEffect(() => {
    load();
  }, [load]);

  // The AI estimate and the annotated text are available for every completed
  // analysis, so run them alongside the similarity report.
  useEffect(() => {
    if (!token || !publicId) return;
    let cancelled = false;
    analysisApi
      .aiDetection(token, publicId)
      .then((result) => {
        if (!cancelled) setAi(result);
      })
      .catch(() => {
        /* the panel keeps its manual retry button */
      });
    analysisApi
      .highlights(token, publicId)
      .then((result) => {
        if (!cancelled) setHighlights(result);
      })
      .catch(() => {
        /* the highlighted document is optional */
      });
    return () => {
      cancelled = true;
    };
  }, [token, publicId]);

  const loadAiDetection = useCallback(async () => {
    if (!token || !publicId) return;
    setLoadingAi(true);
    try {
      setAi(await analysisApi.aiDetection(token, publicId));
    } catch (err) {
      toast.error(
        err instanceof Error
          ? err.message
          : "The AI-authorship estimate could not be run.",
      );
    } finally {
      setLoadingAi(false);
    }
  }, [token, publicId]);

  async function handleDownload() {
    if (!token || !publicId) return;
    setDownloading(true);
    try {
      const blob = await downloadReport(token, publicId);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `OpenCheckAI-${publicId}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      toast.success("Report downloaded");
    } catch (err) {
      toast.error(
        err instanceof Error
          ? err.message
          : "The report could not be downloaded.",
      );
    } finally {
      setDownloading(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-9 w-72" />
        <div className="grid gap-6 lg:grid-cols-3">
          <Skeleton className="h-64 rounded-2xl lg:col-span-1" />
          <Skeleton className="h-64 rounded-2xl lg:col-span-2" />
        </div>
      </div>
    );
  }

  if (error || !analysis) {
    return (
      <div className="space-y-6">
        <PageHeader title="Analysis unavailable" />
        <p
          role="alert"
          className="rounded-xl border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive"
        >
          {error ?? "This analysis could not be found."}
        </p>
        <Button asChild variant="outline" size="sm">
          <Link href="/history">
            <ChevronLeft />
            Back to history
          </Link>
        </Button>
      </div>
    );
  }

  const distribution = analysis.distribution ?? {};
  const breakdown = analysis.source_breakdown ?? [];
  const methodology = analysis.methodology ?? {};
  const matched = analysis.matches ?? [];

  return (
    <div className="space-y-8">
      <PageHeader
        title={analysis.document_name}
        description={`Completed ${new Date(
          analysis.completed_at ?? analysis.created_at,
        ).toLocaleString()} · ${analysis.processing_ms.toLocaleString()} ms`}
        action={
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={load}
              disabled={loading}
            >
              <RefreshCw className={loading ? "animate-spin" : undefined} />
              Refresh
            </Button>
            <Button size="sm" onClick={handleDownload} disabled={downloading}>
              {downloading ? (
                <Loader2 className="animate-spin" />
              ) : (
                <Download />
              )}
              {downloading ? "Preparing…" : "Download PDF"}
            </Button>
          </div>
        }
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="flex flex-col items-center justify-center p-6">
          <SimilarityGauge value={analysis.overall_similarity} />
          <dl className="mt-6 grid w-full grid-cols-2 gap-4 text-center">
            <div>
              <dt className="text-xs text-muted-foreground">Originality</dt>
              <dd className="mt-1 text-lg font-semibold tabular-nums text-foreground">
                {analysis.originality_score.toFixed(1)}%
              </dd>
            </div>
            <div>
              <dt className="text-xs text-muted-foreground">Peak match</dt>
              <dd className="mt-1 text-lg font-semibold tabular-nums text-foreground">
                {asPercent(analysis.max_similarity).toFixed(1)}%
              </dd>
            </div>
          </dl>
        </Card>

        <Card className="p-6 lg:col-span-2">
          <h2 className="text-base font-semibold text-foreground">
            Match distribution
          </h2>
          <p className="mt-1 text-sm text-muted-foreground">
            {analysis.matched_passages} of {analysis.total_passages} passages
            matched across {analysis.matched_documents} source
            {analysis.matched_documents === 1 ? "" : "s"}.
          </p>

          <div className="mt-5 space-y-4">
            {(
              [
                ["high", analysis.high_count, "High"],
                ["medium", analysis.medium_count, "Medium"],
                ["low", analysis.low_count, "Low"],
              ] as const
            ).map(([key, count, label]) => {
              const pct =
                analysis.total_passages > 0
                  ? (count / analysis.total_passages) * 100
                  : 0;
              return (
                <div key={key}>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-foreground">{label} similarity</span>
                    <span className="tabular-nums text-muted-foreground">
                      {count} ({pct.toFixed(0)}%)
                    </span>
                  </div>
                  <Progress value={pct} className="mt-1.5 h-2" />
                </div>
              );
            })}
          </div>

          {breakdown.length > 0 && (
            <>
              <h3 className="mt-7 text-sm font-semibold text-foreground">
                Sources
              </h3>
              <ul className="mt-2 divide-y divide-border">
                {breakdown.map((source) => (
                  <li
                    key={source.source_document_id ?? source.source_document_name}
                    className="flex items-center justify-between gap-4 py-2.5 text-sm"
                  >
                    <span className="min-w-0 truncate text-foreground">
                      {source.source_document_name}
                    </span>
                    <span className="shrink-0 tabular-nums text-muted-foreground">
                      {asPercent(source.max_similarity).toFixed(1)}% max ·{" "}
                      {source.matched_passages} passage
                      {source.matched_passages === 1 ? "" : "s"}
                    </span>
                  </li>
                ))}
              </ul>
            </>
          )}
        </Card>
      </div>

      {/* Annotated document */}
      <Card className="p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-foreground">
              Highlighted document
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Sentences flagged as likely AI-generated or copied from the
              reference corpus, marked in the text.
            </p>
          </div>
        </div>

        {highlights ? (
          <HighlightedDocument
            className="mt-5"
            segments={highlights.segments}
          />
        ) : (
          <p className="mt-5 text-sm text-muted-foreground">
            The annotated text could not be loaded.
          </p>
        )}
      </Card>

      {/* AI authorship */}
      <Card className="p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-foreground">
              AI-authorship estimate
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              A classifier, a language model&apos;s perplexity and sentence-length
              variation, combined into one estimate.
            </p>
          </div>
          {ai ? (
            <span className="text-sm font-medium text-foreground">
              {ai.overall_ai_probability.toFixed(1)}% likely AI ·{" "}
              {ai.verdict}
            </span>
          ) : (
            <Button
              variant="outline"
              size="sm"
              onClick={loadAiDetection}
              disabled={loadingAi}
            >
              {loadingAi ? (
                <Loader2 className="animate-spin" />
              ) : (
                <BrainCircuit />
              )}
              {loadingAi ? "Estimating…" : "Run estimate"}
            </Button>
          )}
        </div>

        {ai && ai.sentence_analysis && ai.sentence_analysis.length > 0 && (
          <ul className="mt-4 space-y-2">
            {ai.sentence_analysis.slice(0, 12).map((sentence, index) => (
              <li
                key={index}
                className="rounded-xl border border-border bg-muted/40 px-3.5 py-3"
              >
                <p className="text-sm text-foreground">{sentence.text}</p>
                <p className="mt-1.5 text-xs tabular-nums text-muted-foreground">
                  {(sentence.ai_probability <= 1
                    ? sentence.ai_probability * 100
                    : sentence.ai_probability
                  ).toFixed(0)}
                  % likely AI
                  {sentence.word_count !== undefined &&
                    sentence.word_count < 8 && (
                      <span className="ml-1.5 normal-case text-muted-foreground">
                        · too short to judge
                      </span>
                    )}
                </p>
              </li>
            ))}
          </ul>
        )}
      </Card>

      {/* Matches */}
      <div>
        <h2 className="text-base font-semibold text-foreground">
          Matched passages
        </h2>
        {matched.length === 0 ? (
          <p className="mt-2 text-sm text-muted-foreground">
            No passages crossed the matching threshold.
          </p>
        ) : (
          <ul className="mt-4 space-y-3">
            {matched.map((match, index) => (
              <li key={`${match.passage_index}-${index}`}>
                <Card className="p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-2 text-sm font-medium text-foreground">
                      <Quote className="h-4 w-4 text-muted-foreground" />
                      {match.source_document_name}
                    </span>
                    <span className="text-xs tabular-nums text-muted-foreground">
                      {asPercent(match.score).toFixed(1)}% overall · tf-idf{" "}
                      {asPercent(match.tfidf_score).toFixed(0)} · semantic{" "}
                      {asPercent(match.semantic_score).toFixed(0)} · jaccard{" "}
                      {asPercent(match.jaccard_score).toFixed(0)}
                    </span>
                  </div>
                  <p className="mt-2.5 text-sm leading-relaxed text-foreground">
                    {match.passage_text}
                  </p>
                  {match.matched_text && match.matched_text !== match.passage_text && (
                    <p className="mt-2 border-l-2 border-primary/40 pl-3 text-sm leading-relaxed text-muted-foreground">
                      {match.matched_text}
                    </p>
                  )}
                </Card>
              </li>
            ))}
          </ul>
        )}
      </div>

      {methodology && Object.keys(methodology).length > 0 && (
        <Card className="p-6">
          <h2 className="text-base font-semibold text-foreground">Methodology</h2>
          <dl className="mt-3 space-y-2 text-sm">
            {Object.entries(methodology).map(([key, value]) => (
              <div key={key} className="flex gap-3">
                <dt className="w-48 shrink-0 capitalize text-muted-foreground">
                  {key.replace(/_/g, " ")}
                </dt>
                <dd className="min-w-0 flex-1 break-words text-foreground">
                  {Array.isArray(value)
                    ? value.join(", ")
                    : typeof value === "object" && value !== null
                      ? Object.entries(value)
                          .map(([k, v]) => `${k}: ${v}`)
                          .join(", ")
                      : String(value)}
                </dd>
              </div>
            ))}
          </dl>
        </Card>
      )}
    </div>
  );
}
