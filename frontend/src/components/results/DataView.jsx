import FindingCard, { Empty, Section } from "../FindingCard.jsx";

export default function DataView({ data, onReview, busy }) {
  const d = data.data_analysis;
  const practice = (title, hint, items, none) => (
    <Section title={title} hint={hint} count={items.length}>
      {items.length === 0 ? <Empty>{none}</Empty> : (
        <ul className="space-y-3">
          {items.map((f) => <FindingCard key={f.id} finding={f} title={f.topic} level={f.concern_level} levelLabel="concern" fields={[["Details", f.description]]} onReview={onReview} busy={busy} />)}
        </ul>
      )}
    </Section>
  );
  return (
    <>
      <Section title="Overview"><p className="max-w-prose leading-relaxed text-neutral-800">{data.overview}</p></Section>

      <Section title="Personal information collected" count={d.collected_data.length}>
        {d.collected_data.length === 0 ? <Empty>No specific data collection was found in the document.</Empty> : (
          <ul className="space-y-3">
            {d.collected_data.map((f) => (
              <FindingCard key={f.id} finding={f} title={f.data_type} level={f.concern_level} levelLabel="concern"
                meta={<span className="text-xs text-neutral-700">{f.mandatory_or_optional}</span>}
                fields={[["Why they collect it", f.purpose], ["Shared with", f.sharing], ["How long they keep it", f.retention], ["Why this level", f.concern_justification]]}
                onReview={onReview} busy={busy} />
            ))}
          </ul>
        )}
      </Section>

      <Section title="Device permissions" count={d.requested_permissions.length}>
        {d.requested_permissions.length === 0 ? <Empty>No device permissions are mentioned in the document.</Empty> : (
          <ul className="space-y-3">
            {d.requested_permissions.map((f) => (
              <FindingCard key={f.id} finding={f} title={f.permission} level={f.concern_level} levelLabel="concern"
                fields={[["Why it's requested", f.purpose], ["Is that reasonable?", f.justification]]} onReview={onReview} busy={busy} />
            ))}
          </ul>
        )}
      </Section>

      {practice("Third-party sharing", "Who else may receive your data.", d.third_party_sharing, "No sharing is described in the document.")}
      {practice("Retention and deletion", "How long data is kept and whether you can have it removed.", [...d.data_retention, ...d.data_deletion_rights], "The document does not say how long data is kept or how to delete it.")}
      {practice("International transfers", "Whether data may leave your country.", d.cross_border_transfer, "No transfers are described in the document.")}
      {practice("Unclear data practices", "Vague or missing details worth asking about.", d.unclear_data_practices, "None identified.")}
    </>
  );
}
