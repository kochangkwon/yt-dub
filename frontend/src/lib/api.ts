import type {
  ApiResponse,
  DubbingResult,
  JobStatusPayload,
  Tone,
  Voice,
} from "../types";

const BASE =
  process.env.NEXT_PUBLIC_API_BASE || "http://localhost:9000";

async function unwrap<T>(res: Response): Promise<T> {
  const body = (await res.json()) as ApiResponse<T>;
  if (!body.success || body.data == null) {
    throw new Error(body.error || `HTTP ${res.status}`);
  }
  return body.data;
}

export const api = {
  audioBase: BASE,

  startDubbing: (url: string, tone: Tone, voice: Voice) =>
    fetch(`${BASE}/api/dubbing/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url, tone, voice }),
    }).then(unwrap<{ job_id: string; status: string }>),

  getStatus: (jobId: string) =>
    fetch(`${BASE}/api/dubbing/status/${jobId}`).then(unwrap<JobStatusPayload>),

  getResult: (jobId: string) =>
    fetch(`${BASE}/api/dubbing/result/${jobId}`).then(unwrap<DubbingResult>),

  getHistory: () =>
    fetch(`${BASE}/api/dubbing/history`).then(
      unwrap<Array<{ video_id: string; tone: Tone; voice: Voice; title: string | null; created_at: string }>>,
    ),
};
