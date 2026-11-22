import { Check } from "lucide-react";
import { useAnalysis } from "../hooks/useAnalysis.jsx";

export const MODES = [
  { id: "summary", title: "Plain language summary", body: "What you're agreeing to, your obligations, the company's rights and key conditions." },
  { id: "risks", title: "Risky clauses", body: "One-sided, unclear or restrictive clauses, with the original wording and what could happen." },
  { id: "data", title: "Data and permissions", body: "What personal data and device access is requested, why, and who it may be shared with." },
];

export default function ModeSelector() {
  const { mode, setMode } = useAnalysis();
  return (
    <fieldset>
      <legend className="sr-only">What do you want to understand?</legend>
      <div className="grid gap-3 md:grid-cols-3">
        {MODES.map((m) => {
          const on = mode === m.id;
          return (
            <label key={m.id} className={`relative cursor-pointer rounded-md border p-4 block ${on ? "border-neutral-900 bg-neutral-50" : "border-neutral-300 hover:border-neutral-500"}`}>
              <input type="radio" name="mode" value={m.id} checked={on} onChange={() => setMode(m.id)} className="sr-only peer" />
              <span className="absolute inset-0 rounded-md peer-focus-visible:outline peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-neutral-900" />
              <span className="flex items-center justify-between font-medium">
                {m.title}
                {on && <Check size={18} aria-hidden="true" />}
              </span>
              <span className="mt-1 block text-sm text-neutral-600">{m.body}</span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
