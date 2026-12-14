"use client";

import { useMemo, useState } from "react";
import { BrainCircuit, CopyCheck, Eye, Info } from "lucide-react";
import { cn } from "@/lib/utils";
import { asPercent } from "@/components/score";
import type { HighlightSegment } from "@/lib/api";

/**
 * Renders a document with the AI-likely and copied sentences marked inline.
 *
 * Each flag is shown with a colour *and* a text marker plus an icon in the
 * legend, so the state never depends on colour alone.
 */

type Flag = "ai" | "plagiarism";

const FLAG_STYLE: Record<
  Flag,
  { className: string; marker: string; label: string }
> = {
  ai: {
    className:
      "rounded-sm bg-accent/25 px-0.5 decoration-accent-foreground/60 decoration-2 underline decoration-dotted underline-offset-2",
    marker: "AI",
    label: "Likely AI-generated",
  },
  plagiarism: {
    className:
      "rounded-sm bg-warning/20 px-0.5 decoration-warning decoration-2 underline underline-offset-2",
    marker: "COPY",
    label: "Copied from the corpus",
  },
};

function FlagChip({ flag, score }: { flag: Flag; score?: number }) {
  const style = FLAG_STYLE[flag];
  return (
    <span
      className={cn(
        "ml-1 inline-flex translate-y-[-1px] items-center gap-1 rounded border border-current/30 bg-card px-1 py-px align-middle text-[0.6rem] font-semibold uppercase tracking-wide",
        flag === "ai" ? "text-accent-foreground" : "text-foreground",
      )}
    >
      {style.marker}
      {typeof score === "number" && (
        <span className="tabular-nums font-normal">
          {asPercent(score).toFixed(0)}%
        </span>
      )}
    </span>
  );
}

export function HighlightedDocument({
  segments,
  className,
}: {
  segments: HighlightSegment[];
  className?: string;
}) {
  const [showPlain, setShowPlain] = useState(false);

  const plainText = useMemo(
    () => segments.map((segment) => segment.text).join(""),
    [segments],
  );

  const counts = useMemo(() => {
    let ai = 0;
    let copied = 0;
    for (const segment of segments) {
      if (segment.is_ai_likely) ai += 1;
      if (segment.plagiarism) copied += 1;
    }
    return { ai, copied };
  }, [segments]);

  if (segments.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">
        The document text could not be annotated.
      </p>
    );
  }

  return (
    <div className={cn("space-y-4", className)}>
      {/* Legend */}
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs">
        <span className="inline-flex items-center gap-1.5 text-foreground">
          <BrainCircuit className="h-3.5 w-3.5 text-accent-foreground" />
          {FLAG_STYLE.ai.label}
          <span className="tabular-nums text-muted-foreground">
            ({counts.ai})
          </span>
        </span>
        <span className="inline-flex items-center gap-1.5 text-foreground">
          <CopyCheck className="h-3.5 w-3.5 text-foreground" />
          {FLAG_STYLE.plagiarism.label}
          <span className="tabular-nums text-muted-foreground">
            ({counts.copied})
          </span>
        </span>
        <button
          type="button"
          onClick={() => setShowPlain((value) => !value)}
          className="ml-auto inline-flex items-center gap-1.5 rounded-md border border-border px-2 py-1 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
          aria-pressed={showPlain}
        >
          <Eye className="h-3.5 w-3.5" />
          {showPlain ? "Show highlights" : "Show plain text"}
        </button>
      </div>

      {/* Document */}
      <div className="rounded-xl border border-border bg-muted/30 p-4">
        <div
          className="whitespace-pre-wrap text-sm leading-7 text-foreground"
          aria-label="Document with AI and plagiarism highlights"
        >
          {showPlain
            ? plainText
            : segments.map((segment) => {
                const flags: Flag[] = [];
                if (segment.is_ai_likely) flags.push("ai");
                if (segment.plagiarism) flags.push("plagiarism");

                if (flags.length === 0) {
                  return <span key={segment.start}>{segment.text}</span>;
                }

                return (
                  <span
                    key={segment.start}
                    className={cn(
                      "rounded-sm px-0.5 underline underline-offset-2",
                      segment.is_ai_likely && FLAG_STYLE.ai.className,
                      segment.plagiarism && FLAG_STYLE.plagiarism.className,
                    )}
                    title={
                      segment.plagiarism
                        ? `Copied from ${segment.plagiarism.source_document_name}`
                        : "Flagged as likely AI-generated"
                    }
                  >
                    {segment.text}
                    {segment.is_ai_likely && (
                      <FlagChip flag="ai" score={segment.ai_probability} />
                    )}
                    {segment.plagiarism && (
                      <FlagChip
                        flag="plagiarism"
                        score={segment.plagiarism.score}
                      />
                    )}
                  </span>
                );
              })}
        </div>
      </div>

      {/* Sources of the copied passages */}
      {segments.some((segment) => segment.plagiarism) && (
        <div className="rounded-xl border border-border bg-card p-4">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-foreground">
            <Info className="h-4 w-4 text-muted-foreground" />
            Where the copied passages came from
          </h3>
          <ul className="mt-3 space-y-2">
            {Array.from(
              new Map(
                segments
                  .filter((segment) => segment.plagiarism)
                  .map((segment) => [
                    segment.plagiarism!.source_document_name,
                    segment.plagiarism!,
                  ]),
              ).values(),
            ).map((plagiarism) => (
              <li
                key={plagiarism.source_document_name}
                className="text-sm text-muted-foreground"
              >
                <span className="font-medium text-foreground">
                  {plagiarism.source_document_name}
                </span>{" "}
                — peak match{" "}
                <span className="tabular-nums text-foreground">
                  {asPercent(plagiarism.score).toFixed(1)}%
                </span>
                {plagiarism.source_text && (
                  <span className="mt-1 block border-l-2 border-border pl-3 italic">
                    “{plagiarism.source_text.slice(0, 220)}
                    {plagiarism.source_text.length > 220 ? "…" : ""}”
                  </span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
