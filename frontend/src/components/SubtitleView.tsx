"use client";

import { useState } from "react";
import type { TranslatedSegment } from "../types";

export function SubtitleView({
  segments,
  currentTime,
}: {
  segments: TranslatedSegment[];
  currentTime: number;
}) {
  const [showOriginal, setShowOriginal] = useState(false);

  const activeId = segments.find(
    (s) => currentTime >= s.start && currentTime < s.start + s.duration,
  )?.id;

  return (
    <div className="border border-neutral-800 rounded-lg bg-neutral-900/40 overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2 border-b border-neutral-800">
        <h3 className="text-sm font-medium text-neutral-200">자막</h3>
        <button
          className="text-xs px-2 py-1 bg-neutral-800 hover:bg-neutral-700 rounded"
          onClick={() => setShowOriginal((v) => !v)}
        >
          {showOriginal ? "번역만" : "원문 표시"}
        </button>
      </div>
      <div className="max-h-[420px] overflow-y-auto">
        {segments.map((s) => {
          const active = s.id === activeId;
          return (
            <div
              key={s.id}
              className={`px-4 py-2 text-sm border-l-2 ${
                active
                  ? "bg-sky-500/10 border-sky-500 text-white"
                  : "border-transparent text-neutral-400"
              }`}
            >
              <div className="text-xs text-neutral-500 mb-1">
                {formatTime(s.start)}
              </div>
              <div>{s.translated_text}</div>
              {showOriginal && (
                <div className="text-xs text-neutral-500 mt-1 italic">
                  {s.original_text}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

function formatTime(sec: number): string {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}
