"use client";

import { useState } from "react";
import { toast } from "sonner";
import { Loader2, ScanSearch, Sparkles, FileText, BrainCircuit } from "lucide-react";
import { PageHeader } from "@/components/app-shell";
import { SimilarityGauge, asPercent } from "@/components/score";
import { HighlightedDocument } from "@/components/highlighted-document";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Textarea } from "@/components/ui/textarea";
import { useAuth } from "@/lib/auth-context";
import { analysisApi, type TextAnalysisResult } from "@/lib/api";

const MIN_CHARS = 100;

export default function TextCheckPage() {
  const { token } = useAuth();
  const [text, setText] = useState("");
  const [result, setResult] = useState<TextAnalysisResult | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const trimmed = text.trim();
  const tooShort = trimmed.length > 0 && trimmed.length < MIN_CHARS;

  async function run() {
    if (!token) return;
    if (trimmed.length < MIN_CHARS) {
      setError(
        `Paste at least ${MIN_CHARS} characters so the check has enough text to work with.`,
      );
      return;
    }

    setRunning(true);
    setError(null);
    try {
      const data = await analysisApi.analyzeText(token, trimmed);
      setResult(data);
      toast.success("Text analysed", {
        description: `${data.similarity.overall_similarity.toFixed(1)}% similarity · ${data.ai_detection.overall_ai_probability.toFixed(0)}% likely AI`,
      });
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "The text could not be analysed. Try again.",
      );
    } finally {
      setRunning(false);
    }
  }

  const similarity = result?.similarity;
  const ai = result?.ai_detection;

  return (
    <div className="space-y-8">
      <PageHeader
        title="Check a text"
        description="Paste any passage to get its similarity against the reference corpus and an AI-authorship estimate. Nothing is stored."
      />

      <Card className="p-5 lg:p-6">
        <div className="space-y-1.5">
          <label
            htmlFor="text"
            className="text-sm font-medium text-foreground"
          >
            Text to analyse
          </label>
          <Textarea
            id="text"
            value={text}
            onChange={(e) => {
              setText(e.target.value);
              if (error) setError(null);
            }}
            placeholder="Paste an abstract, an essay or a single paragraph…"
            rows={10}
            className="text-base leading-relaxed"
            aria-invalid={tooShort}
          />
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <span>
              {trimmed.length.toLocaleString()} characters ·{" "}
              {trimmed ? trimmed.split(/\s+/).filter(Boolean).length : 0} words
            </span>
            <span>Minimum {MIN_CHARS} characters</span>
          </div>
        </div>

        {error && (
          <p
            role="alert"
            className="mt-4 rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive"
          >
            {error}
          </p>
        )}

        <div className="mt-5 flex flex-wrap items-center gap-3">
          <Button onClick={run} disabled={running || trimmed.length === 0}>
            {running ? (
              <>
                <Loader2 className="animate-spin" />
                Analysing…
              </>
            ) : (
              <>
                <ScanSearch />
                Analyse text
              </>
            )}
          </Button>
          {result && (
            <Button
              variant="ghost"
              onClick={() => {
                setResult(null);
                setText("");
              }}
            >
              Clear
            </Button>
          )}
        </div>
      </Card>

      {result && similarity && ai && (
        <div className="grid gap-6 lg:grid-cols-2">
          {/* Similarity */}
          <Card className="p-6">
            <div className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-muted-foreground" />
              <h2 className="text-base font-semibold text-foreground">Similarity</h2>
            </div>

            <div className="mt-5 flex flex-col items-center">
              <SimilarityGauge value={similarity.overall_similarity} />
              <p className="mt-4 text-sm text-muted-foreground">
                {similarity.matched_passages} of {similarity.total_passages}{" "}
                passages matched across {similarity.matched_documents} source
                {similarity.matched_documents === 1 ? "" : "s"}.
              </p>
            </div>

            <dl className="mt-6 grid grid-cols-3 gap-3 text-center">
              <div>
                <dt className="text-xs text-muted-foreground">Originality</dt>
                <dd className="mt-1 text-lg font-semibold tabular-nums text-foreground">
                  {similarity.originality_score.toFixed(1)}%
                </dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">Peak match</dt>
                <dd className="mt-1 text-lg font-semibold tabular-nums text-foreground">
                  {asPercent(similarity.max_similarity).toFixed(1)}%
                </dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">Sources</dt>
                <dd className="mt-1 text-lg font-semibold tabular-nums text-foreground">
                  {similarity.matched_documents}
                </dd>
              </div>
            </dl>

            <div className="mt-6 space-y-3">
              {(
                [
                  ["high", similarity.high_count, "High"],
                  ["medium", similarity.medium_count, "Medium"],
                  ["low", similarity.low_count, "Low"],
                ] as const
              ).map(([key, count, label]) => {
                const pct =
                  similarity.total_passages > 0
                    ? (count / similarity.total_passages) * 100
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

            {similarity.source_breakdown.length > 0 && (
              <>
                <h3 className="mt-7 text-sm font-semibold text-foreground">
                  Sources
                </h3>
                <ul className="mt-2 divide-y divide-border">
                  {similarity.source_breakdown.map((source) => (
                    <li
                      key={source.source_document_id ?? source.source_document_name}
                      className="flex items-center justify-between gap-4 py-2.5 text-sm"
                    >
                      <span className="min-w-0 truncate text-foreground">
                        {source.source_document_name}
                      </span>
                      <span className="shrink-0 tabular-nums text-muted-foreground">
                        {asPercent(source.max_similarity).toFixed(1)}% max
                      </span>
                    </li>
                  ))}
                </ul>
              </>
            )}

            {similarity.matches.length > 0 && (
              <>
                <h3 className="mt-7 text-sm font-semibold text-foreground">
                  Matched passages
                </h3>
                <ul className="mt-2 space-y-2">
                  {similarity.matches.map((match, index) => (
                    <li
                      key={`${match.passage_index}-${index}`}
                      className="rounded-xl border border-border bg-muted/40 px-3.5 py-3"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-xs font-medium text-foreground">
                          {match.source_document_name}
                        </span>
                        <span className="text-xs tabular-nums text-muted-foreground">
                          {asPercent(match.score).toFixed(1)}% match
                        </span>
                      </div>
                      <p className="mt-1.5 text-sm leading-relaxed text-foreground">
                        {match.passage_text}
                      </p>
                    </li>
                  ))}
                </ul>
              </>
            )}
          </Card>

          {/* AI authorship */}
          <Card className="p-6">
            <div className="flex items-center gap-2">
              <BrainCircuit className="h-4 w-4 text-muted-foreground" />
              <h2 className="text-base font-semibold text-foreground">
                AI authorship
              </h2>
            </div>

            <div className="mt-5 flex flex-col items-center">
              <SimilarityGauge
                value={ai.overall_ai_probability}
                label="likely AI"
                tone="ai"
              />
              <p className="mt-4 text-sm font-medium text-foreground">
                {ai.verdict}
              </p>
              <p className="mt-1 text-xs text-muted-foreground">
                {ai.overall_ai_probability.toFixed(1)}% likely AI-generated
              </p>
            </div>

            {ai.metrics && (
              <dl className="mt-6 space-y-2.5 text-sm">
                {Object.entries(ai.metrics).map(([key, value]) => (
                  <div key={key} className="flex justify-between">
                    <dt className="capitalize text-muted-foreground">{key}</dt>
                    <dd className="font-medium tabular-nums text-foreground">
                      {value.toFixed(2)}
                    </dd>
                  </div>
                ))}
              </dl>
            )}

            {ai.sentence_analysis && ai.sentence_analysis.length > 0 && (
              <>
                <h3 className="mt-7 text-sm font-semibold text-foreground">
                  Sentence by sentence
                </h3>
                <ul className="mt-2 space-y-2">
                  {ai.sentence_analysis.slice(0, 20).map((sentence, index) => (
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
              </>
            )}

            <p className="mt-6 flex items-start gap-2 text-xs leading-relaxed text-muted-foreground">
              <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              This is an automated estimate produced by a classifier. It cannot
              prove authorship and should be read alongside a human review.
            </p>
          </Card>
        </div>
      )}

      {result && result.highlights.length > 0 && (
        <Card className="p-6">
          <h2 className="text-base font-semibold text-foreground">
            Highlighted text
          </h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Sentences flagged as likely AI-generated or copied from the
            reference corpus, marked in the text.
          </p>
          <HighlightedDocument className="mt-5" segments={result.highlights} />
        </Card>
      )}
    </div>
  );
}
