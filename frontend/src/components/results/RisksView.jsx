import FindingCard, { Empty, Section } from "../FindingCard.jsx";

export default function RisksView({ data, onReview, busy }) {
  const group = (title, hint, items) => (
    <Section title={title} hint={hint} count={items.length}>
      {items.length === 0 ? <Empty>None found.</Empty> : (
        <ul className="space-y-3">
          {items.map((f, i) => (
            <FindingCard
              key={f.id} finding={f} title={f.clause_title} level={f.severity} levelLabel="impact" defaultOpen={i === 0 && f.severity === "High"}
              meta={<span className="text-xs text-neutral-700">{f.confidence} confidence</span>}
              fields={[
                ["What it means", f.plain_language],
                ["Why it matters", f.why_it_matters],
                ["What could happen", f.possible_consequence],
                ["Why this level", f.severity_justification],
              ]}
              onReview={onReview} busy={busy}
            />
          ))}
        </ul>
      )}
    </Section>
  );
  return (
    <>
      <Section title="Overall assessment" hint="Impact levels show how much a clause could affect you. They are not a ruling on whether it is legal.">
        <p className="max-w-prose leading-relaxed text-neutral-800">{data.risk_assessment}</p>
      </Section>
      {group("Clauses to look at closely", "Terms that may be one-sided or costly.", data.risky_clauses)}
      {group("Unclear wording", "Terms that could be read more than one way.", data.ambiguous_clauses)}
      {group("Unusual restrictions", "Limits on what you may do.", data.unusual_restrictions)}
      <Section title="Questions you could ask the company">
        {data.recommended_questions.length === 0 ? <Empty>None suggested.</Empty> : (
          <ul className="list-disc pl-5 space-y-1 text-sm text-neutral-800">{data.recommended_questions.map((q, i) => <li key={i}>{q}</li>)}</ul>
        )}
      </Section>
    </>
  );
}
