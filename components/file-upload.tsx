"use client"

import type React from "react"

import { useState } from "react"
import { Upload, FileText, Loader2, ClipboardType } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Card } from "@/components/ui/card"
import { Textarea } from "@/components/ui/textarea"
import { useRouter } from "next/navigation"
import { toast } from "sonner"
import { apiClient } from "@/lib/api"

export function FileUpload() {
  const [file, setFile] = useState<File | null>(null)
  const [mode, setMode] = useState<"file" | "text">("file")
  const [text, setText] = useState("")
  const [studentName, setStudentName] = useState("")
  const [isUploading, setIsUploading] = useState(false)
  const [isDragging, setIsDragging] = useState(false)
  const router = useRouter()

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0]
      const validExtensions = [".pdf", ".docx", ".txt"]
      const fileExtension = "." + selectedFile.name.split(".").pop()?.toLowerCase()

      if (validExtensions.includes(fileExtension)) {
        setFile(selectedFile)
      } else {
        toast.error("Invalid file type. Please upload PDF, DOCX, or TXT files.")
      }
    }
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)

    const droppedFile = e.dataTransfer.files[0]
    if (droppedFile) {
      const validExtensions = [".pdf", ".docx", ".txt"]
      const fileExtension = "." + droppedFile.name.split(".").pop()?.toLowerCase()

      if (validExtensions.includes(fileExtension)) {
        setFile(droppedFile)
      } else {
        toast.error("Invalid file type. Please upload PDF, DOCX, or TXT files.")
      }
    }
  }

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(true)
  }

  const handleDragLeave = () => {
    setIsDragging(false)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    const pasted = text.trim()
    if (mode === "text") {
      if (pasted.length < 50) {
        toast.error("Paste at least 50 characters of text to analyse.")
        return
      }
    } else if (!file) {
      toast.error("Please select a file to analyze")
      return
    }

    setIsUploading(true)

    try {
      console.log("[v0] Starting document analysis...")

      const timeoutPromise = new Promise((_, reject) =>
        setTimeout(() => reject(new Error("Analysis timeout - please try again")), 30000),
      )

      const analysisPromise = apiClient.analyzeDocument({
        file: file as File,
        studentName: studentName || undefined,
        includeAiCheck: true,
        includePlagiarismCheck: true,
        text: mode === "text" ? pasted : undefined,
      })

      const data = (await Promise.race([analysisPromise, timeoutPromise])) as any

      console.log("[v0] Analysis complete, navigating to results...")
      toast.success("Analysis complete!")

      router.push(`/results/${data.report_id}`)
    } catch (error) {
      console.error("[v0] Error during file upload:", error)
      toast.error(error instanceof Error ? error.message : "Failed to analyze document")
    } finally {
      setIsUploading(false)
    }
  }

  return (
    <Card className="p-8">
      <div
        role="tablist"
        aria-label="Input type"
        className="mb-6 inline-flex rounded-xl border border-border bg-muted/50 p-1"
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
          <Upload className="h-4 w-4" />
          Upload a file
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

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Student Name Input */}
        <div className="space-y-2">
          <Label htmlFor="studentName">Student Name (Optional)</Label>
          <Input
            id="studentName"
            placeholder="Enter student name"
            value={studentName}
            onChange={(e) => setStudentName(e.target.value)}
            disabled={isUploading}
          />
        </div>

        {mode === "text" ? (
          <div className="space-y-2">
            <Label htmlFor="pastedText">Text to analyze</Label>
            <Textarea
              id="pastedText"
              rows={10}
              placeholder="Paste an abstract, an essay or a single paragraph…"
              value={text}
              onChange={(e) => setText(e.target.value)}
              disabled={isUploading}
              className="text-base leading-relaxed"
            />
            <p className="text-xs text-muted-foreground">
              {text.trim().length.toLocaleString()} characters · minimum 50
            </p>
          </div>
        ) : (
          <div
            className={`border-2 border-dashed rounded-lg p-12 text-center transition-colors ${
              isDragging ? "border-primary bg-primary/5" : "border-border"
            }`}
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
          >
            <input
              type="file"
              id="fileInput"
              className="sr-only"
              accept=".pdf,.docx,.txt"
              onChange={handleFileChange}
              disabled={isUploading}
            />

            {file ? (
              <div className="space-y-4">
                <FileText className="h-12 w-12 mx-auto text-primary" />
                <div>
                  <p className="font-medium text-foreground">{file.name}</p>
                  <p className="text-sm text-muted-foreground">{(file.size / 1024).toFixed(2)} KB</p>
                </div>
                <Button type="button" variant="outline" onClick={() => setFile(null)} disabled={isUploading}>
                  Change File
                </Button>
              </div>
            ) : (
              <div className="space-y-4">
                <Upload className="h-12 w-12 mx-auto text-muted-foreground" />
                <div>
                  <label htmlFor="fileInput" className="cursor-pointer">
                    <span className="text-primary font-medium hover:underline">Click to upload</span>
                    <span className="text-muted-foreground"> or drag and drop</span>
                  </label>
                  <p className="text-sm text-muted-foreground mt-2">PDF, DOCX, or TXT (Max 10MB)</p>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Submit Button */}
        <Button type="submit" className="w-full" disabled={isUploading || (mode === "file" ? !file : text.trim().length < 50)}>
          {isUploading ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Analyzing Document...
            </>
          ) : (
            "Analyze Document (AI + Plagiarism)"
          )}
        </Button>
      </form>
    </Card>
  )
}
