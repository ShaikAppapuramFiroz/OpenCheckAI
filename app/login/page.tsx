"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2, ShieldCheck, Sparkles } from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Logo } from "@/components/app-shell";

type Mode = "signin" | "signup";

export default function LoginPage() {
  const { login, register, isAuthenticated, isLoading } = useAuth();
  const router = useRouter();

  const [mode, setMode] = useState<Mode>("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [institution, setInstitution] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!isLoading && isAuthenticated) router.replace("/dashboard");
  }, [isLoading, isAuthenticated, router]);

  function validate() {
    const errors: Record<string, string> = {};
    if (!email.trim()) errors.email = "Enter your email address.";
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim()))
      errors.email = "Enter a valid email address.";
    if (!password) errors.password = "Enter your password.";
    else if (mode === "signup" && password.length < 8)
      errors.password = "Use at least 8 characters.";
    if (mode === "signup" && !fullName.trim())
      errors.full_name = "Enter your name.";
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setFormError(null);
    if (!validate()) return;

    setSubmitting(true);
    try {
      if (mode === "signin") {
        await login(email.trim(), password);
      } else {
        await register({
          email: email.trim(),
          password,
          full_name: fullName.trim(),
          institution: institution.trim() || undefined,
        });
      }
      router.replace("/dashboard");
    } catch (error) {
      setFormError(
        error instanceof Error ? error.message : "Something went wrong. Try again.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  const switchMode = (next: Mode) => {
    setMode(next);
    setFieldErrors({});
    setFormError(null);
  };

  return (
    <main className="grid min-h-screen lg:grid-cols-2">
      {/* Form */}
      <section className="flex items-center justify-center px-5 py-12 sm:px-10">
        <div className="w-full max-w-sm">
          <div className="mb-8 lg:hidden">
            <Logo />
          </div>

          <h1 className="text-2xl font-bold tracking-tight text-navy dark:text-foreground">
            {mode === "signin" ? "Sign in" : "Create your account"}
          </h1>
          <p className="mt-1.5 text-sm text-muted-foreground">
            {mode === "signin"
              ? "Access your analyses, documents and reference corpus."
              : "Start checking submissions against your own reference corpus."}
          </p>

          <form onSubmit={handleSubmit} className="mt-7 space-y-4" noValidate>
            {mode === "signup" && (
              <div className="space-y-1.5">
                <Label htmlFor="full_name">Full name</Label>
                <Input
                  id="full_name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  autoComplete="name"
                  placeholder="Ada Lovelace"
                  aria-invalid={Boolean(fieldErrors.full_name)}
                  className="h-11"
                />
                {fieldErrors.full_name && (
                  <p className="text-xs text-destructive">{fieldErrors.full_name}</p>
                )}
              </div>
            )}

            {mode === "signup" && (
              <div className="space-y-1.5">
                <Label htmlFor="institution">Institution (optional)</Label>
                <Input
                  id="institution"
                  value={institution}
                  onChange={(e) => setInstitution(e.target.value)}
                  autoComplete="organization"
                  placeholder="University of Edinburgh"
                  className="h-11"
                />
              </div>
            )}

            <div className="space-y-1.5">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                inputMode="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="email"
                placeholder="you@institution.edu"
                aria-invalid={Boolean(fieldErrors.email)}
                className="h-11"
              />
              {fieldErrors.email && (
                <p className="text-xs text-destructive">{fieldErrors.email}</p>
              )}
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete={mode === "signin" ? "current-password" : "new-password"}
                placeholder="••••••••"
                aria-invalid={Boolean(fieldErrors.password)}
                className="h-11"
              />
              {fieldErrors.password && (
                <p className="text-xs text-destructive">{fieldErrors.password}</p>
              )}
            </div>

            {formError && (
              <p
                role="alert"
                className="rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive"
              >
                {formError}
              </p>
            )}

            <Button type="submit" className="h-11 w-full" disabled={submitting}>
              {submitting ? (
                <>
                  <Loader2 className="animate-spin" />
                  {mode === "signin" ? "Signing in…" : "Creating account…"}
                </>
              ) : mode === "signin" ? (
                "Sign in"
              ) : (
                "Create account"
              )}
            </Button>
          </form>

          <p className="mt-5 text-sm text-muted-foreground">
            {mode === "signin" ? "No account yet? " : "Already registered? "}
            <button
              type="button"
              onClick={() => switchMode(mode === "signin" ? "signup" : "signin")}
              className="font-medium text-primary underline-offset-4 hover:underline"
            >
              {mode === "signin" ? "Create one" : "Sign in"}
            </button>
          </p>

          <p className="mt-8 text-xs text-muted-foreground">
            <Link href="/" className="underline-offset-4 hover:underline">
              Back to the overview
            </Link>
          </p>
        </div>
      </section>

      {/* Brand panel */}
      <aside className="relative hidden overflow-hidden bg-navy lg:block">
        <div className="absolute inset-0 bg-gradient-brand opacity-90" />
        <div className="relative flex h-full flex-col justify-between p-12 text-white">
          <div className="flex items-center gap-2.5">
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-white/15 backdrop-blur">
              <ShieldCheck className="h-5 w-5" />
            </span>
            <span className="text-[15px] font-bold tracking-tight">OpenCheckAI</span>
          </div>

          <div className="max-w-md space-y-5">
            <h2 className="text-3xl font-bold leading-tight tracking-tight">
              Similarity and AI-authorship checks for academic submissions.
            </h2>
            <p className="text-white/80">
              Compare submissions against your own reference corpus with TF-IDF,
              semantic embeddings and shingle matching — all running on your own
              infrastructure.
            </p>
            <ul className="space-y-2.5 text-sm text-white/85">
              <li className="flex items-center gap-2.5">
                <Sparkles className="h-4 w-4 shrink-0" />
                Passage-level evidence with source attribution
              </li>
              <li className="flex items-center gap-2.5">
                <Sparkles className="h-4 w-4 shrink-0" />
                Downloadable PDF reports for every analysis
              </li>
              <li className="flex items-center gap-2.5">
                <Sparkles className="h-4 w-4 shrink-0" />
                No external API calls, no per-document cost
              </li>
            </ul>
          </div>

          <p className="text-xs text-white/60">
            OpenCheckAI assists review. It does not replace human judgement.
          </p>
        </div>
      </aside>
    </main>
  );
}
