"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { toast } from "sonner";
import {
  Loader2,
  UploadCloud,
  FileText,
  Trash2,
  RefreshCw,
  ScanSearch,
  ClipboardType,
} from "lucide-react";
import { PageHeader } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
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
import { analysisApi, documentsApi, type DocumentRecord } from "@/lib/api";

type Stage = "idle" | "uploading" | "analysing";

const ACCEPTED = ".pdf,.docx,.txt,.md";

export default function UploadPage() {
  const { token } = useAuth();
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);

  const [file, setFile] = useState<File | null>(null);
  const [mode, setMode] = useState<"file" | "text">("file");
  const [text, setText] = useState("");
  const [textTitle, setTextTitle] = useState("");
  const [scope, setScope] = useState<"corpus" | "documents" | "all">("corpus");
  const [comparisonId, setComparisonId] = useState<string>("none");
  const [stage, setStage] = useState<Stage>("idle");
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);

  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [loadingDocs, setLoadingDocs] = useState(true);
  const [docsError, setDocsError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const loadDocuments = useCallback(async () => {
    if (!token) return;
    setLoadingDocs(true);
    setDocsError(null);
    try {
      const data = await documentsApi.list(token, "paper");
      setDocuments(data.documents);
    } catch (err) {
      setDocsError(
        err instanceof Error ? err.message : "Your documents could not be loaded.",
      );
    } finally {
      setLoadingDocs(false);
    }
  }, [token]);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  function pickFile(next: File | undefined) {
    if (!next) return;
    setError(null);
    setFile(next);
  }

  async function runAnalysis() {
    if (!token) return;

    const pasted = text.trim();
    if (mode === "text") {
      if (pasted.length < 100) {
        setError("Paste at least 100 characters so the analysis has enough text.");
        return;
      }
    } else if (!file) {
      setError("Choose a document to analyse first.");
      return;
    }

    setError(null);
    setStage("uploading");
    let documentId: number;
    try {
      if (mode === "text") {
        const created = await documentsApi.createFromText(
          token,
          pasted,
          textTitle.trim() || undefined,
          "paper",
        );
        documentId = created.document.id;
        setStage("analysing");
        toast.success("Text stored", { description: created.document.filename });
      } else {
        const uploaded = await documentsApi.upload(token, file as File, "paper");
        documentId = uploaded.document.id;
        setStage("analysing");
        toast.success("Document uploaded", {
          description: uploaded.document.filename,
        });
      }
    } catch (err) {
      setStage("idle");
      setError(
        err instanceof Error
          ? err.message
          : mode === "text"
            ? "The text could not be stored. Try again."
            : "The document could not be uploaded. Try again.",
      );
      return;
    }

    try {
      const analysis = await analysisApi.compare(token, {
        document_id: documentId,
        comparison_document_id:
          comparisonId === "none" ? null : Number(comparisonId),
        scope,
      });

      const finished = await pollUntilDone(analysis.public_id);
      if (finished.status === "completed") {
        toast.success("Analysis complete", {
          description: `${finished.overall_similarity.toFixed(1)}% overall similarity.`,
        });
        router.push(`/analysis/${finished.public_id}`);
        return;
      }
      setStage("idle");
      setError(
        finished.error_message ??
          "The analysis could not be completed. Try again from the history page.",
      );
    } catch (err) {
      setStage("idle");
      setError(
        err instanceof Error ? err.message : "The analysis failed. Try again.",
      );
    }
  }

  async function pollUntilDone(publicId: string) {
    if (!token) throw new Error("Not authenticated");
    for (let attempt = 0; attempt < 90; attempt += 1) {
      await new Promise((resolve) => setTimeout(resolve, 1500));
      const current = await analysisApi.get(token, publicId);
      if (current.status === "completed" || current.status === "failed") {
        return current;
      }
    }
    throw new Error("The analysis is taking longer than expected.");
  }

  async function removeDocument(id: number) {
    if (!token) return;
    try {
      await documentsApi.remove(token, id);
      toast.success("Document deleted");
      setDocuments((prev) => prev.filter((doc) => doc.id !== id));
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "The document could not be deleted.",
      );
    } finally {
      setDeletingId(null);
    }
  }

  const busy = stage !== "idle";

  return (
    <div className="space-y-8">
      <PageHeader
        title="New analysis"
        description="Upload a submission and compare it against the reference corpus or your own documents."
      />

      <div className="grid gap-6 lg:grid-cols-5">
        <Card className="p-5 lg:col-span-3">
          <h2 className="text-base font-semibold text-foreground">Document</h2>

          <div
            role="tablist"
            aria-label="Input type"
            className="mt-3 inline-flex rounded-xl border border-border bg-muted/50 p-1"
          >
            <button
              type="button"
              role="tab"
              aria-selected={mode === "file"}
              onClick={() => setMode("file")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                mode === "file"
                  ? "bg-card text-foreground shadow-xs"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              <UploadCloud className="h-4 w-4" />
              File
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === "text"}
              onClick={() => setMode("text")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                mode === "text"
                  ? "bg-card text-foreground shadow-xs"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              <ClipboardType className="h-4 w-4" />
              Paste text
            </button>
          </div>

          {mode === "text" ? (
            <div className="mt-4 space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="text_title">Title (optional)</Label>
                <Input
                  id="text_title"
                  value={textTitle}
                  onChange={(e) => setTextTitle(e.target.value)}
                  placeholder="Chapter 2 — Discussion"
                  disabled={busy}
                  className="h-10"
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="pasted_text">Text</Label>
                <Textarea
                  id="pasted_text"
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  placeholder="Paste the passage or essay you want to analyse…"
                  rows={9}
                  disabled={busy}
                  className="text-base leading-relaxed"
                />
                <p className="text-xs text-muted-foreground">
                  {text.trim().length.toLocaleString()} characters · minimum 100
                </p>
              </div>
            </div>
          ) : (
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragging(true);
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragging(false);
                pickFile(e.dataTransfer.files?.[0]);
              }}
              className={`mt-4 rounded-2xl border border-dashed p-8 text-center transition-colors ${
                dragging
                  ? "border-primary bg-primary/5"
                  : "border-border bg-muted/30"
              }`}
            >
              <UploadCloud className="mx-auto h-8 w-8 text-muted-foreground" />
              {file ? (
                <>
                  <p className="mt-3 truncate text-sm font-medium text-foreground">
                    {file.name}
                  </p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {(file.size / 1024).toFixed(0)} KB
                  </p>
                </>
              ) : (
                <p className="mt-3 text-sm text-muted-foreground">
                  Drag a file here, or choose one from your computer.
                </p>
              )}

              <div className="mt-4 flex items-center justify-center gap-2">
                <Input
                  ref={inputRef}
                  type="file"
                  accept={ACCEPTED}
                  className="hidden"
                  onChange={(e) => pickFile(e.target.files?.[0])}
                />
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={busy}
                  onClick={() => inputRef.current?.click()}
                >
                  {file ? "Choose another file" : "Choose file"}
                </Button>
                {file && (
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    disabled={busy}
                    onClick={() => setFile(null)}
                  >
                    Remove
                  </Button>
                )}
              </div>
              <p className="mt-3 text-xs text-muted-foreground">
                PDF, DOCX or TXT · up to 10 MB
              </p>
            </div>
          )}

          <div className="mt-6 grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="scope">Compare against</Label>
              <Select
                value={scope}
                onValueChange={(value) =>
                  setScope(value as "corpus" | "documents" | "all")
                }
                disabled={busy}
              >
                <SelectTrigger id="scope">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="corpus">Reference corpus</SelectItem>
                  <SelectItem value="documents">My other documents</SelectItem>
                  <SelectItem value="all">Corpus and my documents</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="comparison">Second document (optional)</Label>
              <Select
                value={comparisonId}
                onValueChange={setComparisonId}
                disabled={busy || documents.length === 0}
              >
                <SelectTrigger id="comparison">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">None</SelectItem>
                  {documents.map((doc) => (
                    <SelectItem key={doc.id} value={String(doc.id)}>
                      {doc.filename}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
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

          <Button
            className="mt-5 h-10 w-full sm:w-auto"
            onClick={runAnalysis}
            disabled={busy || (mode === "file" ? !file : text.trim().length < 100)}
          >
            {busy ? (
              <>
                <Loader2 className="animate-spin" />
                {stage === "uploading"
                  ? mode === "text"
                    ? "Saving text…"
                    : "Uploading…"
                  : "Analysing…"}
              </>
            ) : (
              <>
                <ScanSearch />
                Run analysis
              </>
            )}
          </Button>
        </Card>

        <Card className="p-5 lg:col-span-2">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-foreground">
              Your documents
            </h2>
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={loadDocuments}
              disabled={loadingDocs}
              aria-label="Refresh documents"
            >
              <RefreshCw className={loadingDocs ? "animate-spin" : undefined} />
            </Button>
          </div>

          {docsError && (
            <p className="mt-3 rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
              {docsError}
            </p>
          )}

          {loadingDocs ? (
            <div className="mt-4 space-y-2">
              {Array.from({ length: 3 }).map((_, i) => (
                <Skeleton key={i} className="h-12 rounded-xl" />
              ))}
            </div>
          ) : documents.length === 0 ? (
            <p className="mt-4 rounded-xl border border-dashed border-border bg-muted/30 px-4 py-8 text-center text-sm text-muted-foreground">
              No documents yet. The next one you upload will be listed here.
            </p>
          ) : (
            <ul className="mt-4 divide-y divide-border">
              {documents.map((doc) => (
                <li
                  key={doc.id}
                  className="flex items-center justify-between gap-3 py-3"
                >
                  <div className="flex min-w-0 items-center gap-2.5">
                    <FileText className="h-4 w-4 shrink-0 text-muted-foreground" />
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-foreground">
                        {doc.filename}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {doc.word_count.toLocaleString()} words ·{" "}
                        {new Date(doc.created_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>

                  <AlertDialog>
                    <AlertDialogTrigger asChild>
                      <Button
                        variant="ghost"
                        size="icon-sm"
                        aria-label={`Delete ${doc.filename}`}
                        disabled={deletingId === doc.id}
                      >
                        {deletingId === doc.id ? (
                          <Loader2 className="animate-spin" />
                        ) : (
                          <Trash2 />
                        )}
                      </Button>
                    </AlertDialogTrigger>
                    <AlertDialogContent>
                      <AlertDialogHeader>
                        <AlertDialogTitle>Delete this document?</AlertDialogTitle>
                        <AlertDialogDescription>
                          “{doc.filename}” will be removed from your library.
                          Analyses that already used it keep their results.
                        </AlertDialogDescription>
                      </AlertDialogHeader>
                      <AlertDialogFooter>
                        <AlertDialogCancel>Cancel</AlertDialogCancel>
                        <AlertDialogAction
                          onClick={() => {
                            setDeletingId(doc.id);
                            removeDocument(doc.id);
                          }}
                        >
                          Delete document
                        </AlertDialogAction>
                      </AlertDialogFooter>
                    </AlertDialogContent>
                  </AlertDialog>
                </li>
              ))}
            </ul>
          )}

          <p className="mt-4 text-xs text-muted-foreground">
            Reference material belongs in the{" "}
            <Link href="/corpus" className="underline underline-offset-4">
              reference corpus
            </Link>
            .
          </p>
        </Card>
      </div>
    </div>
  );
}
