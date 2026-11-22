import FindingCard, { Empty, Section } from "../FindingCard.jsx";

export default function SummaryView({ data, onReview, busy }) {
  const stmts = (title, hint, items) => (
    <Section title={title} hint={hint} count={items.length}>
      {items.length === 0 ? <Empty>Nothing found in the document.</Empty> : (
        <ul className="space-y-3">
          {items.map((f) => <FindingCard key={f.id} finding={f} title={f.statement} fields={[]} onReview={onReview} busy={busy} />)}
        </ul>
      )}
    </Section>
  );
  return (
    <>
      <Section title="Overview"><p className="max-w-prose leading-relaxed text-neutral-800">{data.overview}</p></Section>
      <Section title="Key points" count={data.key_points.length}>
        {data.key_points.length === 0 ? <Empty>No key points could be tied to the document text.</Empty> : (
          <ul className="space-y-3">
            {data.key_points.map((f) => <FindingCard key={f.id} finding={f} title={f.topic} fields={[["In plain language", f.explanation]]} onReview={onReview} busy={busy} />)}
          </ul>
        )}
      </Section>
      {stmts("What you must do", "Your responsibilities under this document.", data.user_obligations)}
      {stmts("What the company can do", "Rights and permissions the company gives itself.", data.company_rights)}
      {stmts("Important conditions", "Limits, fees, renewals, deadlines and termination terms.", data.important_conditions)}
      <Section title="Missing or unclear information" hint="Things you might expect the document to explain, but it doesn't, or does vaguely.">
        {data.missing_or_unclear_information.length === 0 ? <Empty>None identified.</Empty> : (
          <ul className="list-disc pl-5 space-y-1 text-sm text-neutral-800">{data.missing_or_unclear_information.map((m, i) => <li key={i}>{m}</li>)}</ul>
        )}
      </Section>
    </>
  );
}
