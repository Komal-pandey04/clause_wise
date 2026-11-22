import { Scale } from "lucide-react";
import { useLocation, useNavigate } from "react-router-dom";

export default function Navbar() {
  const nav = useNavigate();
  const { pathname } = useLocation();

  const goTo = (id) => {
    const scroll = () => (id ? document.getElementById(id)?.scrollIntoView({ behavior: "smooth" }) : window.scrollTo({ top: 0, behavior: "smooth" }));
    if (pathname === "/") scroll();
    else { nav("/"); setTimeout(scroll, 60); }
  };
  const link = "text-sm text-neutral-600 hover:text-neutral-900 py-2";

  return (
    <header className="border-b border-neutral-200 bg-white/90 backdrop-blur sticky top-0 z-20">
      <nav className="max-w-5xl mx-auto px-5 h-14 flex items-center justify-between" aria-label="Main">
        <button onClick={() => goTo(null)} className="flex items-center gap-2 font-serif text-xl font-semibold">
          <Scale size={20} aria-hidden="true" /> Clausewise
        </button>
        <div className="flex items-center gap-5">
          <button className={link} onClick={() => goTo(null)}>Home</button>
          <button className={link} onClick={() => goTo("how-it-works")}>How it works</button>
          <button className={link} onClick={() => goTo("about")}>About</button>
        </div>
      </nav>
    </header>
  );
}
