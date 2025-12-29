import { ResultsView } from "@/components/results-view"

interface PageProps {
  params: Promise<{
    reportId: string
  }>
}

export default async function ResultsPage({ params }: PageProps) {
  const { reportId } = await params

  return (
    <main className="min-h-screen bg-background">
      <ResultsView reportId={reportId} />
    </main>
  )
}
