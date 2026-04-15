"use client";

import { useEffect, useRef } from "react";
import type { TranslatedSegment } from "../types";

interface Opts {
  segments: TranslatedSegment[];
  audioBase: string;
  currentTime: number;
  playing: boolean;
  volume: number; // 0..1
  muteOriginal: boolean;
}

/**
 * 영상 현재 시간에 맞는 세그먼트 오디오를 재생.
 * 세그먼트 전환 시 이전 오디오 정지.
 */
export function useDubbingAudio({
  segments,
  audioBase,
  currentTime,
  playing,
  volume,
  muteOriginal,
}: Opts) {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const activeIdRef = useRef<number | null>(null);

  useEffect(() => {
    if (!audioRef.current) {
      audioRef.current = new Audio();
      audioRef.current.preload = "auto";
    }
    audioRef.current.volume = Math.max(0, Math.min(1, volume));
  }, [volume]);

  useEffect(() => {
    const a = audioRef.current;
    if (!a) return;
    if (!playing) {
      a.pause();
      return;
    }
    const seg = segments.find(
      (s) => currentTime >= s.start && currentTime < s.start + s.duration,
    );
    if (!seg || !seg.audio_url) {
      if (activeIdRef.current !== null) {
        a.pause();
        activeIdRef.current = null;
      }
      return;
    }
    if (activeIdRef.current !== seg.id) {
      a.src = `${audioBase}${seg.audio_url}`;
      // 오버런 방지: TTS가 원본 구간보다 길 때만 빨리 재생.
      // 짧을 때는 자연 속도 유지, 뒤쪽은 침묵.
      const dur = seg.audio_duration ?? seg.duration;
      const raw = seg.duration > 0 ? dur / seg.duration : 1;
      a.playbackRate = Math.min(2.5, Math.max(1.0, raw));
      const offset = Math.max(0, currentTime - seg.start);
      a.currentTime = offset * a.playbackRate;
      a.play().catch(() => {});
      activeIdRef.current = seg.id;
    }
  }, [currentTime, playing, segments, audioBase]);

  useEffect(() => {
    return () => {
      audioRef.current?.pause();
    };
  }, []);

  // muteOriginal은 상위(useYouTubePlayer)에서 볼륨 제어로 처리
  void muteOriginal;
}
