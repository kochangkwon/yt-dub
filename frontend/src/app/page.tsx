"use client";

import { useEffect, useRef, useState } from "react";
import { UrlInput } from "../components/UrlInput";
import { ProgressBar } from "../components/ProgressBar";
import { VideoPlayer } from "../components/VideoPlayer";
import { api } from "../lib/api";
import type { DubbingResult, JobStatus, Tone, Voice } from "../types";

export default function Home() {
  const [jobId, setJobId] = useState<string | null>(null);
  const [status, setStatus] = useState<JobStatus>("queued");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<DubbingResult | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => () => {
    if (pollRef.current) clearInterval(pollRef.current);
  }, []);

  const startJob = async (url: string, tone: Tone, voice: Voice) => {
    setError(null);
    setResult(null);
    setProgress(0);
    setStatus("queued");
    try {
      const { job_id } = await api.startDubbing(url, tone, voice);
      setJobId(job_id);
      if (pollRef.current) clearInterval(pollRef.current);
      pollRef.current = setInterval(async () => {
        try {
          const s = await api.getStatus(job_id);
          setStatus(s.status);
          setProgress(s.progress);
          if (s.status === "ready") {
            if (pollRef.current) clearInterval(pollRef.current);
            const r = await api.getResult(job_id);
            setResult(r);
          } else if (s.status === "failed") {
            if (pollRef.current) clearInterval(pollRef.current);
          }
        } catch (e) {
          setError(String((e as Error).message));
          if (pollRef.current) clearInterval(pollRef.current);
        }
      }, 1500);
    } catch (e) {
      setError(String((e as Error).message));
      setStatus("failed");
    }
  };

  const busy = jobId !== null && status !== "ready" && status !== "failed";

  return (
    <main className="min-h-screen bg-neutral-950 text-neutral-100">
      <div className="max-w-5xl mx-auto px-4 py-8 flex flex-col gap-6">
        <header className="flex items-baseline justify-between">
          <h1 className="text-2xl font-bold">YT-Dub</h1>
          <p className="text-sm text-neutral-400">
            YouTube 자막 → Claude 번역 → 더빙 재생
          </p>
        </header>

        <UrlInput disabled={busy} onSubmit={startJob} />

        {jobId && (
          <ProgressBar status={status} progress={progress} error={error} />
        )}

        {result && <VideoPlayer result={result} />}
      </div>
    </main>
  );
}
