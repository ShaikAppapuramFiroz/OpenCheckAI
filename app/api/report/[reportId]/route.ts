import { NextResponse } from "next/server"
import { getReport } from "@/lib/storage"

export async function GET(
  request: Request,
  { params }: { params: Promise<{ reportId: string }> },
) {
  try {
    const { reportId } = await params
    console.log("[v0] Fetching report:", reportId)

    const report = getReport(reportId)

    if (!report) {
      console.log("[v0] Report not found:", reportId)
      return NextResponse.json({ error: "Report not found" }, { status: 404 })
    }

    console.log("[v0] Report found:", reportId)
    return NextResponse.json(report)
  } catch (error) {
    console.error("[v0] Error fetching report:", error)
    return NextResponse.json({ error: "Failed to fetch report" }, { status: 500 })
  }
}
