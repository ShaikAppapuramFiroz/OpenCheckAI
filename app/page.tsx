"use client";

import { useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Shield, Sparkles, FileCheck } from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";

export default function Home() {
  const { isAuthenticated, isLoading } = useAuth();
  const router = useRouter();

  // Every part of OpenCheckAI sits behind an account, so the landing page
  // sends visitors straight to the sign-in screen.
  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.replace("/login");
    }
  }, [isLoading, isAuthenticated, router]);

  if (isLoading) {
    return (
      <main className="min-h-screen bg-background">
        <div className="container mx-auto space-y-6 px-4 py-20">
          <Skeleton className="mx-auto h-12 w-80" />
          <Skeleton className="mx-auto h-6 w-full max-w-xl" />
          <Skeleton className="mx-auto h-11 w-48" />
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-background">
      <header className="sticky top-0 z-50 border-b border-border bg-card/50 backdrop-blur-sm">
        <div className="container mx-auto flex items-center justify-between px-4 py-4">
          <div className="flex items-center gap-2">
            <Shield className="h-6 w-6 text-primary" />
            <h1 className="text-xl font-semibold text-foreground">OpenCheckAI</h1>
          </div>
          <nav className="flex items-center gap-6">
            <a
              href="#how-it-works"
              className="text-sm text-muted-foreground transition-colors hover:text-foreground"
            >
              How It Works
            </a>
            <Link
              href="/login"
              className="text-sm font-medium text-foreground transition-colors hover:text-primary"
            >
              Sign in
            </Link>
          </nav>
        </div>
      </header>

      <section className="container mx-auto space-y-6 px-4 py-20 text-center">
        <div className="mx-auto max-w-4xl space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/10 px-3 py-1 text-sm font-medium text-primary">
            <Sparkles className="h-4 w-4" />
            Open Source Academic Integrity Tool
          </div>

          <h2 className="text-balance text-5xl font-bold leading-tight text-foreground lg:text-6xl">
            AI Content &amp; Plagiarism Detection System
          </h2>

          <p className="mx-auto max-w-2xl text-balance text-xl text-muted-foreground">
            Complete, open-source alternative for detecting AI-generated content
            and plagiarism in academic submissions. Free forever.
          </p>

          <div className="flex items-center justify-center gap-4 pt-4">
            <Button asChild size="lg">
              <Link href="/login">Sign in to start</Link>
            </Button>
            <Button asChild size="lg" variant="outline">
              <Link href="/login">Create an account</Link>
            </Button>
          </div>

          <p className="text-sm text-muted-foreground">
            Analyses are only available to signed-in users.
          </p>
        </div>
      </section>

      <section id="how-it-works" className="bg-muted/30 px-4 py-16">
        <div className="container mx-auto space-y-8 text-center">
          <h3 className="text-3xl font-bold text-foreground">How It Works</h3>

          <div className="grid gap-8 pt-8 md:grid-cols-3">
            <div className="space-y-3">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10">
                <FileCheck className="h-6 w-6 text-primary" />
              </div>
              <h4 className="font-semibold text-foreground">1. Upload Document</h4>
              <p className="text-sm text-muted-foreground">
                Submit your academic document in PDF, DOCX, or TXT format
              </p>
            </div>

            <div className="space-y-3">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-lg bg-accent/10">
                <Sparkles className="h-6 w-6 text-accent" />
              </div>
              <h4 className="font-semibold text-foreground">2. AI Analysis</h4>
              <p className="text-sm text-muted-foreground">
                Advanced models analyze perplexity, burstiness, and linguistic
                patterns
              </p>
            </div>

            <div className="space-y-3">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-lg bg-success/10">
                <Shield className="h-6 w-6 text-success" />
              </div>
              <h4 className="font-semibold text-foreground">3. Get Report</h4>
              <p className="text-sm text-muted-foreground">
                Receive detailed analysis with highlighted sections and
                downloadable PDF
              </p>
            </div>
          </div>
        </div>
      </section>

      <footer className="mt-16 border-t border-border py-12">
        <div className="container mx-auto px-4 text-center text-sm text-muted-foreground">
          <p>OpenCheckAI — Open Source Academic Integrity Detection System</p>
          <p className="mt-2">Built with Next.js and Advanced AI Analysis</p>
        </div>
      </footer>
    </main>
  );
}
