import { useMemo, useState } from "react";
import { ToxicityChart } from "./components/ToxicityChart";
import { api } from "./api";
import { formatNumber, videoBandColor } from "./utils";

const emptyState = {
  status: "idle", // idle | loading | error | ready
  message: "",
  analysis: null,
};

export default function App() {
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const [state, setState] = useState(emptyState);
  const [topicFilter, setTopicFilter] = useState("all");
  const [bandFilter, setBandFilter] = useState("all");

  const filteredComments = useMemo(() => {
    if (!state.analysis) return [];
    return state.analysis.comments.filter((c) => {
      const topicOk =
        topicFilter === "all" || c.topicId === Number(topicFilter);
      const bandOk = bandFilter === "all" || c.toxicityBand === bandFilter;
      return topicOk && bandOk;
    });
  }, [state.analysis, topicFilter, bandFilter]);

  const handleAnalyze = async () => {
    if (!youtubeUrl) {
      setState((s) => ({
        ...s,
        status: "error",
        message: "Paste a YouTube URL first.",
      }));
      return;
    }
    setState({
      status: "loading",
      message: "Analyzing comments...",
      analysis: null,
    });
    try {
      const { data } = await api.analyze(youtubeUrl);
      setState({ status: "ready", message: "", analysis: data });
    } catch (error) {
      const detail = error?.response?.data?.detail || error.message;
      setState({ status: "error", message: detail, analysis: null });
    }
  };

  const resetFilters = () => {
    setTopicFilter("all");
    setBandFilter("all");
  };

  const summary = state.analysis?.summary;
  const topics = state.analysis?.topics || [];
  const bandChartData = summary
    ? [
        { name: "Safe", value: summary.bandDistribution.safe, band: "safe" },
        {
          name: "Borderline",
          value: summary.bandDistribution.borderline,
          band: "borderline",
        },
        { name: "Toxic", value: summary.bandDistribution.toxic, band: "toxic" },
      ]
    : [];

  return (
    <div className="page">
      <header className="hero">
        <div>
          <p className="eyebrow">
            YouTube Comment Topic &amp; Toxicity Explorer
          </p>
          <h1>Find out how toxic the comment section is</h1>
          <p className="lede">
            Paste a YouTube link and get instant topics, toxicity breakdowns.
            Everything is self hosted.
          </p>
          <div className="input-row">
            <input
              type="url"
              placeholder="https://www.youtube.com/watch?v=VIDEO_ID"
              value={youtubeUrl}
              onChange={(e) => setYoutubeUrl(e.target.value)}
            />
            <button
              onClick={handleAnalyze}
              disabled={state.status === "loading"}
            >
              {state.status === "loading" ? "Crunching..." : "Analyze comments"}
            </button>
          </div>
          {state.status === "error" && <p className="error">{state.message}</p>}
          {state.status === "loading" && (
            <p className="muted">{state.message}</p>
          )}
        </div>
              </header>

      {state.analysis && (
        <>
          <section className="summary">
            <div className="card">
              <p className="muted">Video</p>
              <h3>{state.analysis.video.title}</h3>
              <p className="muted">
                {state.analysis.video.channel || "Unknown channel"} ·{" "}
                {state.analysis.video.videoId}
              </p>
            </div>
            <div className="card">
              <p className="muted">Overall toxicity</p>
              <div className="score-row">
                <div className="score">
                  {summary.videoToxicityScore.toFixed(2)}
                </div>
                <div>
                  <p
                    className="label"
                    style={{
                      color: videoBandColor(summary.videoToxicityScore),
                    }}
                  >
                    {summary.videoToxicityLabel}
                  </p>
                  <p className="muted">
                    {Math.round(summary.bandDistribution.toxic * 100)}% toxic ·{" "}
                    {Math.round(summary.bandDistribution.borderline * 100)}%
                    borderline
                  </p>
                </div>
              </div>
            </div>
            <div className="card chart-card">
              <p className="muted">Toxicity distribution</p>
              <ToxicityChart data={bandChartData} />
            </div>
          </section>

          <section className="topics">
            <div className="section-header">
              <div>
                <p className="muted">Topics</p>
                <h2>What people talk about</h2>
              </div>
              <button className="ghost" onClick={resetFilters}>
                Reset filters
              </button>
            </div>
            <div className="topics-grid">
              {topics.map((topic) => (
                <button
                  key={topic.topicId}
                  className={`topic-card ${topicFilter === String(topic.topicId) ? "active" : ""}`}
                  onClick={() =>
                    setTopicFilter((current) =>
                      current === String(topic.topicId)
                        ? "all"
                        : String(topic.topicId),
                    )
                  }
                >
                  <p className="muted">Topic {topic.topicId}</p>
                  <h3>{topic.label}</h3>
                  <p className="muted">
                    {topic.numComments} comments · avg toxicity{" "}
                    {topic.avgToxicity.toFixed(2)}
                  </p>
                </button>
              ))}
            </div>
          </section>

          <section className="comments">
            <div className="section-header">
              <div>
                <p className="muted">Comments</p>
                <h2>Dive into the examples</h2>
              </div>
              <div className="filters">
                <select
                  value={topicFilter}
                  onChange={(e) => setTopicFilter(e.target.value)}
                >
                  <option value="all">All topics</option>
                  {topics.map((topic) => (
                    <option key={topic.topicId} value={topic.topicId}>
                      {topic.label}
                    </option>
                  ))}
                </select>
                <select
                  value={bandFilter}
                  onChange={(e) => setBandFilter(e.target.value)}
                >
                  <option value="all">All bands</option>
                  <option value="safe">Safe</option>
                  <option value="borderline">Borderline</option>
                  <option value="toxic">Toxic</option>
                </select>
              </div>
            </div>

            <div className="comment-list">
              {filteredComments.length === 0 && (
                <p className="muted">No comments match these filters.</p>
              )}
              {filteredComments.map((comment) => (
                <article key={comment.commentId} className="comment-card">
                  <div className="comment-header">
                    <span className={`pill pill-${comment.toxicityBand}`}>
                      {comment.toxicityBand}
                    </span>
                    <span className="muted">
                      Topic {comment.topicId} ·{" "}
                      {comment.publishTime || "no timestamp"}
                    </span>
                  </div>
                  <p className="comment-text">{comment.text}</p>
                  <div className="comment-footer">
                    <span className="muted">
                      {formatNumber(comment.likes)} likes
                    </span>
                    <span className="muted">
                      Toxicity {comment.toxicityScore.toFixed(2)} (
                      {comment.toxicityBand})
                    </span>
                  </div>
                </article>
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
