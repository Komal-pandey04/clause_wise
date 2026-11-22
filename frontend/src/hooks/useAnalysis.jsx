import { createContext, useCallback, useContext, useRef, useState } from "react";
import { analyzePdf, analyzeText } from "../services/api.js";

const Ctx = createContext(null);
export const useAnalysis = () => useContext(Ctx);

export const MAX_PDF_BYTES = 10 * 1024 * 1024;
export const MIN_TEXT_CHARS = 200;

export function AnalysisProvider({ children }) {
  const [inputType, setInputType] = useState("text");
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);
  const [mode, setMode] = useState(null);
  const [status, setStatus] = useState("idle"); // idle | loading | error
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const busy = useRef(false);

  const inputValid = inputType === "text" ? text.trim().length >= MIN_TEXT_CHARS : !!file;
  const canAnalyse = inputValid && !!mode && status !== "loading";

  const run = useCallback(async () => {
    if (busy.current || !canAnalyse) return false; // blocks duplicate submissions
    busy.current = true;
    setStatus("loading");
    setError(null);
    try {
      const data = inputType === "text" ? await analyzeText({ text, mode }) : await analyzePdf({ file, mode });
      setResult(data);
      setStatus("idle");
      return true;
    } catch (e) {
      setError(e);
      setStatus("error");
      return false;
    } finally {
      busy.current = false;
    }
  }, [canAnalyse, inputType, text, file, mode]);

  const reset = () => { setText(""); setFile(null); setMode(null); setResult(null); setError(null); setStatus("idle"); };

  return (
    <Ctx.Provider value={{ inputType, setInputType, text, setText, file, setFile, mode, setMode, status, error, setError, result, setResult, inputValid, canAnalyse, run, reset }}>
      {children}
    </Ctx.Provider>
  );
}
