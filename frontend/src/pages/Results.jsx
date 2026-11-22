import { ArrowLeft, Check, Copy, FilePlus2, Info } from "lucide-react";
import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import DataView from "../components/results/DataView.jsx";
import RisksView from "../components/results/RisksView.jsx";
import SummaryView from "../components/results/SummaryView.jsx";
import { useAnalysis } from "../hooks/useAnalysis.jsx";
import { submitReview } from "../services/api.js";
import { MODE_LABELS, toPlainText } from "../services/format.js";
import { reviewCounts, withStatus } from "../services/review.js";

const INTRO = {
  summary: "Here is what this document says, in plain language. Expand any point to see the original wording it is based on.",
  risks: "These are passages that could work against you, or that are worded unclearly. Expand a card to see the original clause and what it could mean for you.",
  data: "This shows what personal information and device access the document describes, why, and who may receive it.",
};

export default function Results() {
  const { result, setResult, reset } = useAnalysis();
  const nav = useNavigate();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const [copied, setCopied] = useState(false);

  if (!result) return <Navigate to="/" replace />;

  const onReview = async (findingId, status) => {
    setBusy(true); setErr(null);
    try {
      await submitReview({ analysisId: result.analysis_id, findingId, status });
      setResult((r) => ({ ...r, summary: withStatus(r.summary, findingId, status), risks: withStatus(r.risks, findingId, status), data: withStatus(r.data, findingId, status) }));
    } catch (e) { setErr(e.message); } finally { setBusy(false); }
  };

  const copy = async () => {
    try { await navigator.clipboard.writeText(toPlainText(result)); setCopied(true); setTimeout(() => setCopied(false), 2000); }
    catch { setErr("Copying isn't available in this browser."); }
  };

  const counts = reviewCounts(result);
  const body = result.mode === "summary" ? <SummaryView data={result.summary} onReview={onReview} busy={busy} />
    : result.mode === "risks" ? <RisksView data={result.risks} onReview={onReview} busy={busy} />
    : <DataView data={result.data} onReview={onReview} busy={busy} />;
  const btn = "inline-flex items-center gap-2 rounded-md border border-neutral-300 px-3 py-2 text-sm hover:border-neutral-900";

  return (
    <div className="max-w-3xl mx-auto px-5 py-10">
      <div className="flex flex-wrap gap-2 mb-8">
        <button className={btn} onClick={() => nav("/")}><ArrowLeft size={16} aria-hidden="true" /> Back to document</button>
        <button className={btn} onClick={copy}>{copied ? <Check size={16} /> : <Copy size={16} />} {copied ? "Copied" : "Copy results"}</button>
        <button className={btn} onClick={() => { reset(); nav("/"); }}><FilePlus2 size={16} aria-hidden="true" /> Analyse another document</button>
      </div>

      <h1 className="text-4xl font-medium">{result.document_type}</h1>
      <p className="mt-2 text-sm text-neutral-600">
        {result.document_name} · {MODE_LABELS[result.mode]} · {new Date(result.analyzed_at).toLocaleString()}
        {result.meta.page_count ? ` · ${result.meta.page_count} pages` : ""}
      </p>
      <p className="mt-4 text-neutral-700 max-w-prose">{INTRO[result.mode]}</p>

      <div role="note" className="mt-6 flex gap-3 rounded-md border border-neutral-400 bg-neutral-50 p-4 text-sm">
        <Info size={18} className="shrink-0 mt-0.5" aria-hidden="true" />
        <div>
          {counts.verified === 0
            ? <p className="font-medium">This analysis was written by an AI and has not been independently verified.</p>
            : <p className="font-medium">{counts.verified} of {counts.total} findings checked by a person{counts.needs ? `, ${counts.needs} flagged for further review` : ""}. The rest are AI-generated and unverified.</p>}
          <p className="text-neutral-600 mt-1">It can misread or miss clauses and is not legal advice. Compare each finding with the original wording and mark it once you've checked it.</p>
        </div>
      </div>
      {result.meta.notes.map((n, i) => <p key={i} className="mt-3 text-sm text-neutral-600">{n}</p>)}
      {err && <p role="alert" className="mt-3 text-sm font-medium">{err}</p>}

      {body}
    </div>
  );
}
