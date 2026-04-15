"use client";

import { useState } from "react";
import type { Tone, Voice } from "../types";

const TONES: { value: Tone; label: string }[] = [
  { value: "tech_talk", label: "기술 발표" },
  { value: "casual", label: "일상 대화" },
  { value: "news", label: "뉴스" },
  { value: "education", label: "교육" },
];

const VOICES: Voice[] = [
  "alloy", "ash", "ballad", "coral", "echo",
  "fable", "nova", "onyx", "sage", "shimmer",
];

interface Props {
  disabled?: boolean;
  onSubmit: (url: string, tone: Tone, voice: Voice) => void;
}

export function UrlInput({ disabled, onSubmit }: Props) {
  const [url, setUrl] = useState("");
  const [tone, setTone] = useState<Tone>("tech_talk");
  const [voice, setVoice] = useState<Voice>("nova");

  return (
    <form
      className="flex flex-col gap-3 p-4 border border-neutral-800 rounded-lg bg-neutral-900/40"
      onSubmit={(e) => {
        e.preventDefault();
        if (url.trim()) onSubmit(url.trim(), tone, voice);
      }}
    >
      <input
        className="w-full px-3 py-2 rounded-md bg-neutral-950 border border-neutral-700 text-neutral-100 placeholder:text-neutral-500 focus:outline-none focus:ring-2 focus:ring-sky-500"
        placeholder="YouTube URL을 입력하세요 (예: https://youtu.be/...)"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        disabled={disabled}
      />
      <div className="flex flex-wrap gap-3">
        <label className="flex items-center gap-2 text-sm text-neutral-300">
          톤
          <select
            className="bg-neutral-950 border border-neutral-700 rounded px-2 py-1"
            value={tone}
            onChange={(e) => setTone(e.target.value as Tone)}
            disabled={disabled}
          >
            {TONES.map((t) => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
        </label>
        <label className="flex items-center gap-2 text-sm text-neutral-300">
          음성
          <select
            className="bg-neutral-950 border border-neutral-700 rounded px-2 py-1"
            value={voice}
            onChange={(e) => setVoice(e.target.value as Voice)}
            disabled={disabled}
          >
            {VOICES.map((v) => (
              <option key={v} value={v}>{v}</option>
            ))}
          </select>
        </label>
        <button
          type="submit"
          disabled={disabled || !url.trim()}
          className="ml-auto px-4 py-2 bg-sky-600 hover:bg-sky-500 disabled:bg-neutral-700 disabled:cursor-not-allowed rounded-md text-white font-medium"
        >
          더빙 시작
        </button>
      </div>
    </form>
  );
}
