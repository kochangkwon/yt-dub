"use client";

import { useEffect, useRef, useState } from "react";

declare global {
  interface Window {
    YT: any;
    onYouTubeIframeAPIReady?: () => void;
  }
}

let apiLoader: Promise<void> | null = null;

function loadYouTubeAPI(): Promise<void> {
  if (apiLoader) return apiLoader;
  apiLoader = new Promise((resolve) => {
    if (typeof window === "undefined") return;
    if (window.YT && window.YT.Player) {
      resolve();
      return;
    }
    const existing = window.onYouTubeIframeAPIReady;
    window.onYouTubeIframeAPIReady = () => {
      existing?.();
      resolve();
    };
    const tag = document.createElement("script");
    tag.src = "https://www.youtube.com/iframe_api";
    document.head.appendChild(tag);
  });
  return apiLoader;
}

export interface YouTubePlayerHandle {
  getCurrentTime: () => number;
  play: () => void;
  pause: () => void;
  seekTo: (s: number) => void;
  setVolume: (v: number) => void; // 0-100
}

export function useYouTubePlayer(videoId: string | null) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const playerRef = useRef<any>(null);
  const [ready, setReady] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);

  useEffect(() => {
    if (!videoId || !containerRef.current) return;
    let cancelled = false;
    let interval: ReturnType<typeof setInterval> | null = null;

    loadYouTubeAPI().then(() => {
      if (cancelled || !containerRef.current) return;
      playerRef.current = new window.YT.Player(containerRef.current, {
        videoId,
        playerVars: { modestbranding: 1, rel: 0 },
        events: {
          onReady: () => setReady(true),
          onStateChange: (e: any) => {
            setPlaying(e.data === window.YT.PlayerState.PLAYING);
          },
        },
      });
      interval = setInterval(() => {
        const p = playerRef.current;
        if (p && typeof p.getCurrentTime === "function") {
          setCurrentTime(p.getCurrentTime());
        }
      }, 200);
    });

    return () => {
      cancelled = true;
      if (interval) clearInterval(interval);
      try {
        playerRef.current?.destroy();
      } catch {}
      playerRef.current = null;
      setReady(false);
    };
  }, [videoId]);

  const handle: YouTubePlayerHandle = {
    getCurrentTime: () => playerRef.current?.getCurrentTime?.() ?? 0,
    play: () => playerRef.current?.playVideo?.(),
    pause: () => playerRef.current?.pauseVideo?.(),
    seekTo: (s: number) => playerRef.current?.seekTo?.(s, true),
    setVolume: (v: number) => playerRef.current?.setVolume?.(v),
  };

  return { containerRef, ready, playing, currentTime, handle };
}
