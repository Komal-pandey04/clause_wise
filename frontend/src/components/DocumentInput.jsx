import { FileText, Upload, X } from "lucide-react";
import { useRef, useState } from "react";
import { MAX_PDF_BYTES, MIN_TEXT_CHARS, useAnalysis } from "../hooks/useAnalysis.jsx";

const fmtSize = (b) => (b < 1024 * 1024 ? `${Math.max(1, Math.round(b / 1024))} KB` : `${(b / 1024 / 1024).toFixed(1)} MB`);

function PasteArea() {
  const { text, setText } = useAnalysis();
  return (
    <div>
      <label htmlFor="doc-text" className="sr-only">Document text</label>
      <textarea
        id="doc-text" value={text} onChange={(e) => setText(e.target.value)} rows={12}
        placeholder="Paste the Terms and Conditions, Privacy Policy or contract here"
        className="w-full rounded-md border border-neutral-300 p-4 text-sm leading-relaxed focus:border-neutral-900 resize-y"
      />
      <div className="mt-2 flex items-center justify-between text-sm text-neutral-500">
        <span>
          {text.length.toLocaleString()} characters
          {text.trim() && text.trim().length < MIN_TEXT_CHARS && ` · add at least ${MIN_TEXT_CHARS} to analyse`}
        </span>
        <button onClick={() => setText("")} disabled={!text} className="underline disabled:no-underline disabled:opacity-40">Clear text</button>
      </div>
    </div>
  );
}

function PdfArea() {
  const { file, setFile } = useAnalysis();
  const [drag, setDrag] = useState(false);
  const [err, setErr] = useState(null);
  const pick = useRef(null);

  const accept = (f) => {
    if (!f) return;
    if (f.size === 0) return setErr("That file is empty.");
    if (!(f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf"))) return setErr("Only PDF files are supported.");
    if (f.size > MAX_PDF_BYTES) return setErr("That file is larger than 10 MB.");
    setErr(null);
    setFile(f);
  };

  if (file)
    return (
      <div className="rounded-md border border-neutral-300 p-4 flex items-center gap-3">
        <FileText size={22} aria-hidden="true" />
        <div className="min-w-0 flex-1">
          <p className="truncate font-medium">{file.name}</p>
          <p className="text-sm text-neutral-500">{fmtSize(file.size)}</p>
        </div>
        <button className="text-sm underline" onClick={() => pick.current?.click()}>Replace</button>
        <button aria-label="Remove file" onClick={() => setFile(null)} className="p-1 rounded hover:bg-neutral-100"><X size={18} /></button>
        <input ref={pick} type="file" accept="application/pdf,.pdf" hidden onChange={(e) => { accept(e.target.files[0]); e.target.value = ""; }} />
      </div>
    );

  return (
    <div>
      <div
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); accept(e.dataTransfer.files[0]); }}
        className={`rounded-md border-2 border-dashed p-10 text-center ${drag ? "border-neutral-900 bg-neutral-50" : "border-neutral-300"}`}
      >
        <Upload className="mx-auto mb-3 text-neutral-500" aria-hidden="true" />
        <p className="font-medium">Drag a PDF here</p>
        <p className="text-sm text-neutral-500 mb-4">or choose a file (up to 10 MB). Scanned PDFs without text can't be read.</p>
        <button onClick={() => pick.current?.click()} className="rounded-md border border-neutral-900 px-4 py-2 text-sm font-medium hover:bg-neutral-900 hover:text-white">Choose PDF</button>
        <input ref={pick} type="file" accept="application/pdf,.pdf" hidden onChange={(e) => { accept(e.target.files[0]); e.target.value = ""; }} />
      </div>
      {err && <p role="alert" className="mt-2 text-sm text-neutral-900 font-medium">{err}</p>}
    </div>
  );
}

export default function DocumentInput() {
  const { inputType, setInputType } = useAnalysis();
  const tab = (id, label) => (
    <button
      role="tab" aria-selected={inputType === id} onClick={() => setInputType(id)}
      className={`px-4 py-2 text-sm font-medium border-b-2 -mb-px ${inputType === id ? "border-neutral-900 text-neutral-900" : "border-transparent text-neutral-500 hover:text-neutral-900"}`}
    >{label}</button>
  );
  return (
    <div>
      <div role="tablist" className="flex border-b border-neutral-200 mb-4">{tab("text", "Paste text")}{tab("pdf", "Upload PDF")}</div>
      {inputType === "text" ? <PasteArea /> : <PdfArea />}
    </div>
  );
}
