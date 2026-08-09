import { useEffect, useRef, useState } from "react";
import {
  Episode,
  Feed,
  Transcript,
  fetchFeed,
  getHealth,
  transcribeEpisode,
  transcribeSample,
  transcribeUpload,
} from "./api";

type Tab = "sample" | "upload" | "feed";

function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

function TranscriptView({ transcript }: { transcript: Transcript }) {
  return (
    <div className="transcript" data-testid="transcript">
      <div className="transcript-meta">
        <span className="badge">{transcript.language}</span>
        <span>{transcript.duration.toFixed(1)}s audio</span>
        <span>{transcript.segments.length} segments</span>
      </div>
      <p className="transcript-text">{transcript.text}</p>
      <ol className="segments">
        {transcript.segments.map((seg, i) => (
          <li key={i}>
            <span className="ts">
              {formatTime(seg.start)}–{formatTime(seg.end)}
            </span>
            <span>{seg.text}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}

export default function App() {
  const [tab, setTab] = useState<Tab>("sample");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [transcript, setTranscript] = useState<Transcript | null>(null);
  const [health, setHealth] = useState<Record<string, unknown> | null>(null);

  const [feedUrl, setFeedUrl] = useState("");
  const [feed, setFeed] = useState<Feed | null>(null);
  const [maxSeconds, setMaxSeconds] = useState(60);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  async function run<T>(fn: () => Promise<T>, onDone?: (r: T) => void) {
    setLoading(true);
    setError(null);
    try {
      const result = await fn();
      onDone?.(result);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  const handleSample = () =>
    run(transcribeSample, (t) => setTranscript(t));

  const handleUpload = () => {
    const file = fileRef.current?.files?.[0];
    if (!file) {
      setError("Choose an audio file first.");
      return;
    }
    run(() => transcribeUpload(file), (t) => setTranscript(t));
  };

  const handleFeed = () =>
    run(() => fetchFeed(feedUrl), (f) => setFeed(f));

  const handleEpisode = (ep: Episode) =>
    run(() => transcribeEpisode(ep.audio_url, maxSeconds), (t) => setTranscript(t));

  return (
    <div className="app">
      <header className="hero">
        <h1>
          <span className="logo">🎙️</span> Transcripod
        </h1>
        <p>Turn podcast audio into searchable text with a local speech model.</p>
        {health && (
          <div className="health" data-testid="health">
            model <strong>{String(health.model)}</strong> · {String(health.device)} ·{" "}
            {String(health.compute_type)}
          </div>
        )}
      </header>

      <nav className="tabs">
        <button className={tab === "sample" ? "active" : ""} onClick={() => setTab("sample")}>
          Sample
        </button>
        <button className={tab === "upload" ? "active" : ""} onClick={() => setTab("upload")}>
          Upload
        </button>
        <button className={tab === "feed" ? "active" : ""} onClick={() => setTab("feed")}>
          Podcast feed
        </button>
      </nav>

      <main className="panel">
        {tab === "sample" && (
          <section>
            <h2>Transcribe the bundled sample</h2>
            <p className="hint">
              A 14-second podcast-style intro ships with the app — a quick way to prove the
              pipeline works end to end.
            </p>
            <button className="primary" onClick={handleSample} disabled={loading}>
              {loading ? "Transcribing…" : "Transcribe sample"}
            </button>
          </section>
        )}

        {tab === "upload" && (
          <section>
            <h2>Transcribe your own audio</h2>
            <p className="hint">Upload an MP3, WAV, M4A, or other common audio file.</p>
            <input ref={fileRef} type="file" accept="audio/*" />
            <button className="primary" onClick={handleUpload} disabled={loading}>
              {loading ? "Transcribing…" : "Transcribe upload"}
            </button>
          </section>
        )}

        {tab === "feed" && (
          <section>
            <h2>Explore a podcast feed</h2>
            <p className="hint">Paste an RSS feed URL, then transcribe an episode preview.</p>
            <div className="row">
              <input
                type="url"
                placeholder="https://example.com/feed.xml"
                value={feedUrl}
                onChange={(e) => setFeedUrl(e.target.value)}
              />
              <button onClick={handleFeed} disabled={loading || !feedUrl}>
                Load feed
              </button>
            </div>
            <label className="max-seconds">
              Preview seconds:{" "}
              <input
                type="number"
                min={5}
                max={600}
                value={maxSeconds}
                onChange={(e) => setMaxSeconds(Number(e.target.value))}
              />
            </label>
            {feed && (
              <div className="feed">
                <h3>{feed.title}</h3>
                <ul className="episodes">
                  {feed.episodes.map((ep, i) => (
                    <li key={i}>
                      <div>
                        <strong>{ep.title}</strong>
                        <div className="ep-meta">{ep.published}</div>
                      </div>
                      <button onClick={() => handleEpisode(ep)} disabled={loading}>
                        Transcribe preview
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>
        )}

        {error && <div className="error" data-testid="error">⚠️ {error}</div>}
        {transcript && <TranscriptView transcript={transcript} />}
      </main>

      <footer className="foot">
        Transcripod runs speech recognition locally with faster-whisper — no audio leaves the
        server.
      </footer>
    </div>
  );
}
