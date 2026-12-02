import { AlertCircle, ArrowRight, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import DocumentInput from "../components/DocumentInput.jsx";
import ModeSelector from "../components/ModeSelector.jsx";
import { useAnalysis } from "../hooks/useAnalysis.jsx";
import { getHealth } from "../services/api.js";

const STEPS = [
  ["Add your document", "Paste the text or upload a PDF. Nothing is stored after the analysis."],
  ["Pick what you want to know", "A plain summary, risky clauses, or what data the service asks for."],
  ["Read the findings", "Each finding shows the original wording next to a plain explanation."],
  ["Check them yourself", "Mark findings as verified or flag them for a closer look."],
];

export default function Home() {
  const a = useAnalysis();
  const nav = useNavigate();
  const [health, setHealth] = useState(null);

  useEffect(() => { getHealth().then(setHealth).catch((e) => setHealth({ error: e })); }, []);

  const submit = async () => { if (await a.run()) nav("/results"); };
  const notConfigured = health && !health.error && !health.llm_configured;

  return (
    <>
      <section className="max-w-5xl mx-auto px-5 pt-16 pb-12 md:pt-24">
        <h1 className="text-5xl md:text-6xl font-medium leading-[1.05] max-w-3xl">Understand What You're Agreeing To.</h1>
        <p className="mt-6 text-lg text-neutral-600 max-w-xl leading-relaxed">
          Upload or paste a terms of service, privacy policy or contract. Clausewise explains it in everyday language and points to the clauses worth a second look, with the original wording beside every explanation.
        </p>
        <button onClick={() => document.getElementById("analyse")?.scrollIntoView({ behavior: "smooth" })} className="mt-8 inline-flex items-center gap-2 rounded-md bg-neutral-900 px-5 py-3 text-white font-medium hover:bg-neutral-700">
          Analyse a Document <ArrowRight size={18} aria-hidden="true" />
        </button>
      </section>

      <section id="analyse" className="border-y border-neutral-200 bg-neutral-50 scroll-mt-14">
        <div className="max-w-5xl mx-auto px-5 py-12 space-y-10">
          {health?.error && <Notice>{health.error.message}</Notice>}
          {notConfigured && <Notice>The AI provider is not configured on the server yet. Copy <code>backend/.env.example</code> to <code>backend/.env</code>, add your <code>GEMINI_API_KEY</code>, and restart the backend.</Notice>}

          <div>
            <h2 className="text-2xl font-medium mb-4">Your document</h2>
            <DocumentInput />
          </div>
          <div>
            <h2 className="text-2xl font-medium mb-4">What do you want to understand?</h2>
            <ModeSelector />
          </div>

          <div>
            <button onClick={submit} disabled={!a.canAnalyse || notConfigured} className="inline-flex items-center gap-2 rounded-md bg-neutral-900 px-6 py-3 text-white font-medium hover:bg-neutral-700 disabled:bg-neutral-300 disabled:cursor-not-allowed">
              {a.status === "loading" ? <><Loader2 className="animate-spin" size={18} aria-hidden="true" /> Analysing. This can take a minute…</> : "Analyse"}
            </button>
            {!a.canAnalyse && a.status !== "loading" && <p className="mt-2 text-sm text-neutral-500">{!a.inputValid ? "Add a document to continue." : "Choose what you want to understand."}</p>}
            {a.status === "error" && a.error && (
              <p role="alert" className="mt-4 flex items-start gap-2 rounded-md border border-neutral-900 bg-white p-3 text-sm">
                <AlertCircle size={18} className="shrink-0 mt-0.5" aria-hidden="true" /> {a.error.message}
              </p>
            )}
          </div>
        </div>
      </section>

      <section id="how-it-works" className="max-w-5xl mx-auto px-5 py-16 scroll-mt-14">
        <h2 className="text-3xl font-medium mb-8">How it works</h2>
        <ol className="grid gap-8 md:grid-cols-4">
          {STEPS.map(([t, d], i) => (
            <li key={t}>
              <span className="font-serif text-3xl text-neutral-400">{i + 1}</span>
              <h3 className="font-sans text-base font-semibold mt-1">{t}</h3>
              <p className="text-sm text-neutral-600 mt-1 leading-relaxed">{d}</p>
            </li>
          ))}
        </ol>
      </section>

      <section id="about" className="max-w-5xl mx-auto px-5 pb-20 scroll-mt-14">
        <h2 className="text-3xl font-medium mb-4">About</h2>
        <div className="max-w-prose space-y-3 text-neutral-700 leading-relaxed">
          <p>Most people accept legal documents without reading them. Clausewise reads them with you: it splits the document into clauses, classifies it, and explains what each important passage means for an ordinary user.</p>
          <p>Every finding quotes the relevant passage directly from the document and includes review controls so you can verify or flag individual items.</p>
        </div>
      </section>
    </>
  );
}

function Notice({ children }) {
  return <p role="status" className="flex items-start gap-2 rounded-md border border-neutral-400 bg-white p-3 text-sm"><AlertCircle size={18} className="shrink-0 mt-0.5" aria-hidden="true" /> <span>{children}</span></p>;
}
