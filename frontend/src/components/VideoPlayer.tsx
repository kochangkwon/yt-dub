"use client";

import { useEffect, useState } from "react";
import { useYouTubePlayer } from "../hooks/useYouTubePlayer";
import { useDubbingAudio } from "../hooks/useDubbingAudio";
import { SubtitleView } from "./SubtitleView";
import type { DubbingResult } from "../types";
import { api } from "../lib/api";

export function VideoPlayer({ result }: { result: DubbingResult }) {
  const { containerRef, currentTime, playing, handle, ready } =
    useYouTubePlayer(result.video_id);

  const [originalVol, setOriginalVol] = useState(20); // 0-100
  const [dubVol, setDubVol] = useState(0.9); // 0-1

  useEffect(() => {
    if (ready) handle.setVolume(originalVol);
  }, [ready, originalVol, handle]);

  useDubbingAudio({
    segments: result.segments,
    audioBase: api.audioBase,
    currentTime,
    playing,
    volume: dubVol,
    muteOriginal: false,
  });

  return (
    <div className="flex flex-col gap-4">
      <div className="aspect-video w-full bg-black rounded-lg overflow-hidden">
        <div ref={containerRef} className="w-full h-full" />
      </div>

      <div className="flex flex-col sm:flex-row gap-4 p-4 border border-neutral-800 rounded-lg bg-neutral-900/40">
        <label className="flex-1 flex items-center gap-3 text-sm text-neutral-300">
          <span className="w-20">원음</span>
          <input
            type="range"
            min={0}
            max={100}
            value={originalVol}
            onChange={(e) => setOriginalVol(Number(e.target.value))}
            className="flex-1"
          />
          <span className="w-10 text-right tabular-nums">{originalVol}</span>
        </label>
        <label className="flex-1 flex items-center gap-3 text-sm text-neutral-300">
          <span className="w-20">더빙</span>
          <input
            type="range"
            min={0}
            max={100}
            value={Math.round(dubVol * 100)}
            onChange={(e) => setDubVol(Number(e.target.value) / 100)}
            className="flex-1"
          />
          <span className="w-10 text-right tabular-nums">
            {Math.round(dubVol * 100)}
          </span>
        </label>
      </div>

      <SubtitleView segments={result.segments} currentTime={currentTime} />
    </div>
  );
}
