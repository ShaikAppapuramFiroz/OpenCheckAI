import { Brain, Search, FileText, BarChart3, Shield, Download } from "lucide-react"

const features = [
  {
    icon: Brain,
    title: "AI Content Detection",
    description:
      "Advanced transformer models analyze perplexity, entropy, and sentence variance to detect AI-generated text",
  },
  {
    icon: Search,
    title: "Plagiarism Detection",
    description: "TF-IDF, sentence embeddings, and shingling techniques compare against web sources and local corpus",
  },
  {
    icon: FileText,
    title: "Multiple Formats",
    description: "Support for PDF, DOCX, and TXT file uploads with automatic text extraction",
  },
  {
    icon: BarChart3,
    title: "Detailed Reports",
    description: "Percentage-based scoring with sentence-level highlighting and visual analytics",
  },
  {
    icon: Shield,
    title: "Open Source & Free",
    description: "Completely free forever with no API costs. Models run locally on your infrastructure",
  },
  {
    icon: Download,
    title: "PDF Reports",
    description: "Generate and download comprehensive PDF reports with evidence and analysis",
  },
]

export function FeatureCards() {
  return (
    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
      {features.map((feature) => (
        <div
          key={feature.title}
          className="p-6 rounded-lg border border-border bg-card hover:border-primary/50 transition-colors"
        >
          <feature.icon className="h-10 w-10 text-primary mb-4" />
          <h3 className="text-lg font-semibold text-foreground mb-2">{feature.title}</h3>
          <p className="text-sm text-muted-foreground leading-relaxed">{feature.description}</p>
        </div>
      ))}
    </div>
  )
}
