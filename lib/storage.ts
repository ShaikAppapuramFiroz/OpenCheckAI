// In-memory storage for analysis reports (in production, use a database)
const reports = new Map<string, any>()

export function saveReport(reportId: string, data: any) {
  reports.set(reportId, data)
  console.log("[v0] Saved report:", reportId)
}

export function getReport(reportId: string) {
  const report = reports.get(reportId)
  console.log("[v0] Retrieved report:", reportId, report ? "found" : "not found")
  return report
}

export function getAllReports() {
  return Array.from(reports.values())
}
