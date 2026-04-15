"use client";

import type { JobStatus } from "../types";

const STATUS_LABEL: Record<JobStatus, string> = {
  queued: "대기 중",
  extracting: "자막 추출",
  translating: "Claude 번역 중",
  generating_tts: "TTS 생성 중",
  ready: "완료",
  failed: "실패",
};

export function ProgressBar({
  status,
  progress,
  error,
}: {
  status: JobStatus;
  progress: number;
  error?: string | null;
}) {
  return (
    <div className="flex flex-col gap-2 p-4 border border-neutral-800 rounded-lg bg-neutral-900/40">
      <div className="flex justify-between text-sm text-neutral-300">
        <span>{STATUS_LABEL[status]}</span>
        <span>{progress}%</span>
      </div>
      <div className="h-2 bg-neutral-800 rounded overflow-hidden">
        <div
          className={`h-full transition-all ${
            status === "failed" ? "bg-red-500" : "bg-sky-500"
          }`}
          style={{ width: `${progress}%` }}
        />
      </div>
      {error && <p className="text-sm text-red-400">{error}</p>}
    </div>
  );
}
