"use client"

import { useState, useEffect } from "react"
import { Card } from "@/components/ui/card"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Loader2, CheckCircle2 } from "lucide-react"

export function BackendLauncher() {
  const [backendStatus, setBackendStatus] = useState<"checking" | "starting" | "online">("checking")
  const [startupAttempts, setStartupAttempts] = useState(0)

  useEffect(() => {
    checkAndAutoStartBackend()
  }, [])

  const checkAndAutoStartBackend = async () => {
    console.log("[v0] Checking backend status...")

    // Check if backend is already online
    try {
      const response = await fetch("http://localhost:8000/health", {
        signal: AbortSignal.timeout(3000),
      })

      if (response.ok) {
        console.log("[v0] Backend is already online")
        setBackendStatus("online")
        return
      }
    } catch {
      console.log("[v0] Backend is offline, attempting auto-start...")
    }

    // Backend is offline, automatically start it
    if (startupAttempts < 3) {
      await autoStartBackend()
    }
  }

  const autoStartBackend = async () => {
    setBackendStatus("starting")
    setStartupAttempts((prev) => prev + 1)

    try {
      console.log("[v0] Calling start-backend API...")
      const response = await fetch("/api/start-backend", {
        method: "POST",
      })

      if (response.ok) {
        console.log("[v0] Backend start command sent successfully")
        // Wait for backend to fully start (10 seconds)
        await new Promise((resolve) => setTimeout(resolve, 10000))

        // Verify it's actually running
        const healthCheck = await fetch("http://localhost:8000/health", {
          signal: AbortSignal.timeout(3000),
        }).catch(() => null)

        if (healthCheck?.ok) {
          console.log("[v0] Backend started successfully!")
          setBackendStatus("online")
        } else {
          // Try again if it didn't start
          console.log("[v0] Backend not responding yet, retrying...")
          setTimeout(() => checkAndAutoStartBackend(), 5000)
        }
      } else {
        console.error("[v0] Failed to start backend")
        setTimeout(() => checkAndAutoStartBackend(), 5000)
      }
    } catch (error) {
      console.error("[v0] Error auto-starting backend:", error)
      setTimeout(() => checkAndAutoStartBackend(), 5000)
    }
  }

  if (backendStatus === "online") {
    return (
      <Card className="p-4 mb-6 bg-green-950/20 border-green-900">
        <Alert className="border-0">
          <CheckCircle2 className="h-4 w-4 text-green-500" />
          <AlertTitle className="text-green-500">System Ready</AlertTitle>
          <AlertDescription className="text-green-400/80">
            Backend server is online and ready to analyze documents.
          </AlertDescription>
        </Alert>
      </Card>
    )
  }

  return (
    <Card className="p-6 mb-6">
      {backendStatus === "checking" && (
        <Alert>
          <Loader2 className="h-4 w-4 animate-spin" />
          <AlertTitle>Initializing System</AlertTitle>
          <AlertDescription>Checking backend connection...</AlertDescription>
        </Alert>
      )}

      {backendStatus === "starting" && (
        <Alert>
          <Loader2 className="h-4 w-4 animate-spin" />
          <AlertTitle>Starting Analysis Server</AlertTitle>
          <AlertDescription>
            The backend server is starting automatically. This may take 10-15 seconds...
            {startupAttempts > 1 && ` (Attempt ${startupAttempts}/3)`}
          </AlertDescription>
        </Alert>
      )}
    </Card>
  )
}
