import { AlertTriangle, ChevronDown, MapPin } from "lucide-react";
import { useState } from "react";
import { Level, StatusBadge } from "./Badges.jsx";
import ReviewControls from "./ReviewControls.jsx";

function Field({ label, children }) {
  if (!children || children === "Not specified in the document") return children === "Not specified in the document" ? (
    <div><dt className="text-sm font-medium">{label}</dt><dd className="text-sm text-neutral-500 italic">Not specified in the document</dd></div>
  ) : null;
  return <div><dt className="text-sm font-medium">{label}</dt><dd className="text-sm text-neutral-700 leading-relaxed">{children}</dd></div>;
}

/** Generic expandable, reviewable finding. `fields` = [[label, text], ...]. */
export default function FindingCard({ finding, title, level, levelLabel, meta, fields, onReview, busy, defaultOpen = false }) {
  const [open, setOpen] = useState(defaultOpen);
  const loc = finding.evidence_location || {};
  const where = [loc.page ? `Page ${loc.page}` : null, loc.section].filter(Boolean).join(" · ");

  return (
    <li className="rounded-md border border-neutral-300 bg-white">
      <button aria-expanded={open} onClick={() => setOpen(!open)} className="w-full text-left p-4 flex items-start gap-3">
        <div className="flex-1 min-w-0">
          <h4 className="font-serif text-lg font-medium leading-snug">{title}</h4>
          <div className="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1.5">
            {level && <Level value={level} label={levelLabel} />}
            {meta}
            <StatusBadge status={finding.review_status} />
          </div>
        </div>
        <ChevronDown size={18} className={`mt-1 shrink-0 transition-transform ${open ? "rotate-180" : ""}`} aria-hidden="true" />
      </button>

      {open && (
        <div className="px-4 pb-4 space-y-4">
          <div>
            <p className="text-sm font-medium mb-1">Original wording</p>
            <blockquote className="border-l-2 border-neutral-400 bg-neutral-50 px-3 py-2 text-sm text-neutral-800 whitespace-pre-wrap">{finding.original_text}</blockquote>
            <div className="mt-1.5 flex flex-wrap gap-x-4 gap-y-1 text-xs text-neutral-600">
              {where && <span className="inline-flex items-center gap-1"><MapPin size={12} aria-hidden="true" /> {where}</span>}
              {finding.quote_verified === false && (
                <span className="inline-flex items-center gap-1 font-medium text-neutral-900"><AlertTriangle size={12} aria-hidden="true" /> Quote not found word-for-word in the document. Check it yourself.</span>
              )}
              {finding.quote_verified === true && <span>Quote matched in the document</span>}
            </div>
          </div>
          <dl className="space-y-3">{fields.map(([l, v]) => <Field key={l} label={l}>{v}</Field>)}</dl>
          <ReviewControls finding={finding} onReview={onReview} busy={busy} />
        </div>
      )}
    </li>
  );
}

export function Section({ title, hint, count, children }) {
  return (
    <section className="mt-10">
      <h3 className="text-2xl font-medium">{title}{count != null && <span className="ml-2 text-base font-sans text-neutral-500">({count})</span>}</h3>
      {hint && <p className="text-sm text-neutral-600 mt-1 max-w-prose">{hint}</p>}
      <div className="mt-4">{children}</div>
    </section>
  );
}

export function Empty({ children }) {
  return <p className="text-sm text-neutral-500 italic">{children}</p>;
}
