import { BadgeCheck, Flag, Hourglass } from "lucide-react";

const DOTS = { High: 3, Medium: 2, Low: 1 };

export function Level({ value, label = "impact" }) {
  const n = DOTS[value] || 0;
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium text-neutral-800" title={`${value} ${label}`}>
      <span aria-hidden="true" className="inline-flex gap-0.5">
        {[1, 2, 3].map((i) => <span key={i} className={`h-2 w-2 rounded-full ${i <= n ? "bg-neutral-900" : "bg-neutral-300"}`} />)}
      </span>
      {value} {label}
    </span>
  );
}

export function StatusBadge({ status }) {
  const map = {
    "Verified by Human": [BadgeCheck, "border-neutral-900 bg-neutral-900 text-white"],
    "Needs Further Review": [Flag, "border-neutral-500 bg-neutral-100 text-neutral-900"],
    "Pending Review": [Hourglass, "border-neutral-300 text-neutral-600"],
  };
  const [Icon, cls] = map[status] || map["Pending Review"];
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs ${cls}`}>
      <Icon size={12} aria-hidden="true" /> {status === "Pending Review" ? "AI finding, not yet reviewed" : status}
    </span>
  );
}
