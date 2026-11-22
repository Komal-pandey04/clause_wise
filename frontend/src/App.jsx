import { Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import Home from "./pages/Home.jsx";
import Results from "./pages/Results.jsx";

export default function App() {
  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />
      <main className="flex-1">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/results" element={<Results />} />
          <Route path="*" element={<Home />} />
        </Routes>
      </main>
      <footer className="border-t border-neutral-200 py-8 text-sm text-neutral-500">
        <p className="max-w-5xl mx-auto px-5">
          Clausewise explains documents in plain language. It is not a law firm and does not give legal advice.
        </p>
      </footer>
    </div>
  );
}
