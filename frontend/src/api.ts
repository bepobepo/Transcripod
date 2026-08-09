export interface Segment {
  start: number;
  end: number;
  text: string;
}

export interface Transcript {
  source: string;
  filename?: string;
  audio_url?: string;
  text: string;
  language: string;
  duration: number;
  segments: Segment[];
}

export interface Episode {
  title: string;
  published: string;
  audio_url: string;
  duration: string;
}

export interface Feed {
  title: string;
  description: string;
  episodes: Episode[];
}

async function parseError(res: Response): Promise<never> {
  let detail = res.statusText;
  try {
    const body = await res.json();
    if (body?.detail) detail = body.detail;
  } catch {
    /* ignore */
  }
  throw new Error(detail);
}

export async function getHealth(): Promise<Record<string, unknown>> {
  const res = await fetch("/api/health");
  if (!res.ok) return parseError(res);
  return res.json();
}

export async function transcribeSample(): Promise<Transcript> {
  const res = await fetch("/api/transcribe/sample", { method: "POST" });
  if (!res.ok) return parseError(res);
  return res.json();
}

export async function transcribeUpload(file: File): Promise<Transcript> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch("/api/transcribe", { method: "POST", body: form });
  if (!res.ok) return parseError(res);
  return res.json();
}

export async function fetchFeed(url: string): Promise<Feed> {
  const res = await fetch("/api/podcast/feed", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  if (!res.ok) return parseError(res);
  return res.json();
}

export async function transcribeEpisode(
  audioUrl: string,
  maxSeconds: number,
): Promise<Transcript> {
  const res = await fetch("/api/podcast/transcribe", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ audio_url: audioUrl, max_seconds: maxSeconds }),
  });
  if (!res.ok) return parseError(res);
  return res.json();
}
