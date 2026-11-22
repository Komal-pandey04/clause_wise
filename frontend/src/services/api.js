import axios from "axios";

const http = axios.create({ baseURL: import.meta.env.VITE_API_URL || "/api", timeout: 300000 });

function toError(e) {
  const d = e.response?.data?.detail;
  if (d && typeof d === "object" && !Array.isArray(d)) return { code: d.code || "error", message: d.message || "Something went wrong." };
  if (Array.isArray(d)) return { code: "invalid_request", message: "The request was not valid." };
  if (e.code === "ECONNABORTED") return { code: "timeout", message: "The analysis took too long. Try a shorter document." };
  if (!e.response) return { code: "network", message: "Cannot reach the server. Check that the backend is running on port 8000." };
  return { code: "error", message: "Something went wrong. Please try again." };
}

async function call(fn) {
  try {
    return (await fn()).data;
  } catch (e) {
    throw toError(e);
  }
}

export const getHealth = () => call(() => http.get("/health"));
export const analyzeText = ({ text, mode, documentName }) =>
  call(() => http.post("/analyze/text", { text, mode, document_name: documentName || null }));
export const analyzePdf = ({ file, mode }) => {
  const fd = new FormData();
  fd.append("file", file);
  fd.append("mode", mode);
  return call(() => http.post("/analyze/pdf", fd));
};
export const submitReview = ({ analysisId, findingId, status }) =>
  call(() => http.post("/review", { analysis_id: analysisId, finding_id: findingId, status }));
