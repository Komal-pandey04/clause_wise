// Helpers that walk a result object and find/update every reviewable finding (objects with id + review_status).
export function collectFindings(node, out = []) {
  if (Array.isArray(node)) node.forEach((n) => collectFindings(n, out));
  else if (node && typeof node === "object") {
    if (node.id && node.review_status) out.push(node);
    Object.values(node).forEach((v) => collectFindings(v, out));
  }
  return out;
}

export function withStatus(node, id, status) {
  if (Array.isArray(node)) return node.map((n) => withStatus(n, id, status));
  if (node && typeof node === "object") {
    const next = Object.fromEntries(Object.entries(node).map(([k, v]) => [k, withStatus(v, id, status)]));
    if (next.id === id && next.review_status) next.review_status = status;
    return next;
  }
  return node;
}

export function reviewCounts(result) {
  const all = collectFindings(result);
  return {
    total: all.length,
    verified: all.filter((f) => f.review_status === "Verified by Human").length,
    needs: all.filter((f) => f.review_status === "Needs Further Review").length,
  };
}
