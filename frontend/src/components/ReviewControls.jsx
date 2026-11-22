import { BadgeCheck, Flag } from "lucide-react";

export default function ReviewControls({ finding, onReview, busy }) {
  const btn = (status, Icon, label) => {
    const on = finding.review_status === status;
    return (
      <button
        disabled={busy} aria-pressed={on} onClick={() => onReview(finding.id, on ? "Pending Review" : status)}
        className={`inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-sm ${on ? "border-neutral-900 bg-neutral-900 text-white" : "border-neutral-300 hover:border-neutral-900"} disabled:opacity-50`}
      ><Icon size={15} aria-hidden="true" /> {label}</button>
    );
  };
  return (
    <div className="flex flex-wrap items-center gap-2 pt-3 border-t border-neutral-200">
      <span className="text-sm text-neutral-600 mr-1">Your review:</span>
      {btn("Verified by Human", BadgeCheck, "I checked this: correct")}
      {btn("Needs Further Review", Flag, "Needs further review")}
    </div>
  );
}
