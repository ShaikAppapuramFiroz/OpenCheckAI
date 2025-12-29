import { NextResponse } from "next/server"
import { spawn } from "child_process"
import { join } from "path"

// Store the backend process globally to keep it running
let backendProcess: any = null

export async function POST() {
  try {
    // Check if backend is already running
    const healthCheck = await fetch("http://localhost:8000/health", {
      signal: AbortSignal.timeout(2000),
    }).catch(() => null)

    if (healthCheck?.ok) {
      return NextResponse.json({ status: "already_running", message: "Backend is already online" })
    }

    // Start backend if not running
    if (!backendProcess) {
      const projectRoot = join(process.cwd())
      const scriptPath = join(projectRoot, "scripts", "start_backend.py")

      backendProcess = spawn("python", [scriptPath], {
        cwd: projectRoot,
        detached: true,
        stdio: "ignore",
      })

      backendProcess.unref() // Allow process to run independently

      // Give it time to start
      await new Promise((resolve) => setTimeout(resolve, 3000))

      return NextResponse.json({
        status: "started",
        message: "Backend server is starting",
        pid: backendProcess.pid,
      })
    }

    return NextResponse.json({ status: "starting", message: "Backend is starting up" })
  } catch (error) {
    console.error("Error starting backend:", error)
    return NextResponse.json(
      { status: "error", message: "Failed to start backend server", error: String(error) },
      { status: 500 },
    )
  }
}

export async function GET() {
  try {
    const response = await fetch("http://localhost:8000/health", {
      signal: AbortSignal.timeout(2000),
    })

    if (response.ok) {
      return NextResponse.json({ status: "online" })
    }

    return NextResponse.json({ status: "offline" })
  } catch {
    return NextResponse.json({ status: "offline" })
  }
}
