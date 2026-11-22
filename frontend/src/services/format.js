export const MODE_LABELS = { summary: "Plain language summary", risks: "Risky clauses", data: "Data and permissions" };

const loc = (l) => [l?.page ? `page ${l.page}` : null, l?.section].filter(Boolean).join(", ");
const quote = (f) => (f.original_text ? `   Original: "${f.original_text}"${loc(f.evidence_location) ? ` (${loc(f.evidence_location)})` : ""}` : "");
const status = (f) => `   Review: ${f.review_status}${f.quote_verified === false ? " (quote not found word-for-word)" : ""}`;

export function toPlainText(a) {
  const L = [`${a.document_name} - ${a.document_type}`, `${MODE_LABELS[a.mode]} - ${new Date(a.analyzed_at).toLocaleString()}`,
    "AI-generated analysis. Not legal advice. Findings marked 'Pending Review' have not been verified by a person.", ""];
  const list = (title, items, line) => {
    if (!items?.length) return;
    L.push(title);
    items.forEach((f, i) => L.push(`${i + 1}. ${line(f)}`, quote(f), status(f)));
    L.push("");
  };
  if (a.summary) {
    const s = a.summary;
    L.push("Overview", s.overview, "");
    list("Key points", s.key_points, (f) => `${f.topic}: ${f.explanation}`);
    list("What you must do", s.user_obligations, (f) => f.statement);
    list("What the company can do", s.company_rights, (f) => f.statement);
    list("Important conditions", s.important_conditions, (f) => f.statement);
    if (s.missing_or_unclear_information.length) L.push("Missing or unclear", ...s.missing_or_unclear_information.map((m) => `- ${m}`));
  }
  if (a.risks) {
    const r = a.risks;
    L.push("Overall assessment", r.risk_assessment, "");
    const c = (f) => `${f.clause_title} [${f.severity} impact, ${f.confidence} confidence]: ${f.plain_language} Why it matters: ${f.why_it_matters} Possible consequence: ${f.possible_consequence}`;
    list("Risky clauses", r.risky_clauses, c);
    list("Unclear clauses", r.ambiguous_clauses, c);
    list("Unusual restrictions", r.unusual_restrictions, c);
    if (r.recommended_questions.length) L.push("Questions to ask", ...r.recommended_questions.map((m) => `- ${m}`));
  }
  if (a.data) {
    const d = a.data.data_analysis;
    L.push("Overview", a.data.overview, "");
    list("Personal information collected", d.collected_data, (f) => `${f.data_type} [${f.concern_level}] purpose: ${f.purpose}; required: ${f.mandatory_or_optional}; sharing: ${f.sharing}; retention: ${f.retention}`);
    list("Device permissions", d.requested_permissions, (f) => `${f.permission} [${f.concern_level}] ${f.purpose}`);
    const p = (f) => `${f.topic} [${f.concern_level}]: ${f.description}`;
    list("Third-party sharing", d.third_party_sharing, p);
    list("Retention", d.data_retention, p);
    list("Deletion rights", d.data_deletion_rights, p);
    list("International transfers", d.cross_border_transfer, p);
    list("Unclear practices", d.unclear_data_practices, p);
  }
  return L.join("\n");
}
