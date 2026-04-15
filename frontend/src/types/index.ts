export type Tone = "tech_talk" | "casual" | "news" | "education";

export type Voice =
  | "alloy" | "ash" | "ballad" | "coral" | "echo"
  | "fable" | "nova" | "onyx" | "sage" | "shimmer";

export type JobStatus =
  | "queued" | "extracting" | "translating"
  | "generating_tts" | "ready" | "failed";

export interface ApiResponse<T> {
  success: boolean;
  data: T | null;
  error: string | null;
}

export interface TranslatedSegment {
  id: number;
  start: number;
  duration: number;
  original_text: string;
  translated_text: string;
  audio_url: string | null;
  audio_duration: number | null;
}

export interface DubbingResult {
  video_id: string;
  tone: Tone;
  voice: Voice;
  segments: TranslatedSegment[];
  total_duration: number;
}

export interface JobStatusPayload {
  status: JobStatus;
  progress: number;
  video_id: string;
}
