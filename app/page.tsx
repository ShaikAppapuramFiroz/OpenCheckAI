import Link from "next/link"
import { FileUpload } from "@/components/file-upload"
import { FeatureCards } from "@/components/feature-cards"
import { Shield, Sparkles, FileCheck } from "lucide-react"

export default function Home() {
  return (
    <main className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border bg-card/50 backdrop-blur-sm sticky top-0 z-50">
        <div className="container mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Shield className="h-6 w-6 text-primary" />
            <h1 className="text-xl font-semibold text-foreground">OpenCheckAI</h1>
          </div>
          <nav className="flex items-center gap-6">
            <a href="#features" className="text-sm text-muted-foreground hover:text-foreground transition-colors">
              Features
            </a>
            <a href="#how-it-works" className="text-sm text-muted-foreground hover:text-foreground transition-colors">
              How It Works
            </a>
            <Link
              href="/login"
              className="text-sm font-medium text-foreground hover:text-primary transition-colors"
            >
              Sign in
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <section className="container mx-auto px-4 py-20 text-center">
        <div className="max-w-4xl mx-auto space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-primary/10 text-primary text-sm font-medium border border-primary/20">
            <Sparkles className="h-4 w-4" />
            Open Source Academic Integrity Tool
          </div>

          <h2 className="text-5xl lg:text-6xl font-bold text-foreground leading-tight text-balance">
            AI Content & Plagiarism Detection System
          </h2>

          <p className="text-xl text-muted-foreground max-w-2xl mx-auto text-balance">
            Complete, open-source alternative for detecting AI-generated content and plagiarism in academic submissions.
            Free forever.
          </p>

          <div className="flex items-center justify-center gap-4 pt-4">
            <Link
              href="/upload"
              className="px-6 py-3 bg-primary text-primary-foreground rounded-lg font-medium hover:bg-primary/90 transition-colors"
            >
              Start Analysis
            </Link>
            <a
              href="#how-it-works"
              className="px-6 py-3 border border-border text-foreground rounded-lg font-medium hover:bg-muted transition-colors"
            >
              Learn More
            </a>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="container mx-auto px-4 py-16">
        <FeatureCards />
      </section>

      {/* Upload Section */}
      <section id="upload" className="container mx-auto px-4 py-16">
        <div className="max-w-4xl mx-auto">
          <div className="text-center mb-12 space-y-4">
            <h3 className="text-3xl font-bold text-foreground">Quick Check</h3>
            <p className="text-muted-foreground text-lg">
              Run an instant, on-device style check without an account. For
              corpus comparisons, reports and history, sign in to the workspace.
            </p>
          </div>
          <FileUpload />
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="container mx-auto px-4 py-16 bg-muted/30">
        <div className="max-w-4xl mx-auto text-center space-y-8">
          <h3 className="text-3xl font-bold text-foreground">How It Works</h3>

          <div className="grid md:grid-cols-3 gap-8 pt-8">
            <div className="space-y-3">
              <div className="w-12 h-12 rounded-lg bg-primary/10 flex items-center justify-center mx-auto">
                <FileCheck className="h-6 w-6 text-primary" />
              </div>
              <h4 className="font-semibold text-foreground">1. Upload Document</h4>
              <p className="text-sm text-muted-foreground">Submit your academic document in PDF, DOCX, or TXT format</p>
            </div>

            <div className="space-y-3">
              <div className="w-12 h-12 rounded-lg bg-accent/10 flex items-center justify-center mx-auto">
                <Sparkles className="h-6 w-6 text-accent" />
              </div>
              <h4 className="font-semibold text-foreground">2. AI Analysis</h4>
              <p className="text-sm text-muted-foreground">
                Advanced models analyze perplexity, burstiness, and linguistic patterns
              </p>
            </div>

            <div className="space-y-3">
              <div className="w-12 h-12 rounded-lg bg-success/10 flex items-center justify-center mx-auto">
                <Shield className="h-6 w-6 text-success" />
              </div>
              <h4 className="font-semibold text-foreground">3. Get Report</h4>
              <p className="text-sm text-muted-foreground">
                Receive detailed analysis with highlighted sections and downloadable PDF
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border py-12 mt-16">
        <div className="container mx-auto px-4 text-center text-muted-foreground text-sm">
          <p>OpenCheckAI - Open Source Academic Integrity Detection System</p>
          <p className="mt-2">Built with Next.js and Advanced AI Analysis</p>
        </div>
      </footer>
    </main>
  )
}
