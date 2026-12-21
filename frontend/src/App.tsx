import { BrowserRouter, Link, NavLink, Route, Routes } from "react-router-dom";
import Home from "./pages/Home";
import Stock from "./pages/Stock";
import { SITE_NAME } from "./config";
import Compare from "./pages/Compare";

function Placeholder({ title }: { title: string }) {
  return (
    <div className="py-20 text-center">
      <h2 className="text-2xl font-bold text-sky-300">{title}</h2>
      <p className="mt-3 text-slate-400">این بخش به زودی ساخته می‌شود.</p>
    </div>
  );
}

const menu = [
  { to: "/", label: "نمادها" },
  { to: "/dashboard", label: "داشبورد بازار" },
  { to: "/ai", label: "هوش مصنوعی" },
  { to: "/compare", label: "مقایسه" },
];

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-slate-950 text-slate-100">
        <header className="border-b border-slate-800 bg-slate-900">
          <div className="mx-auto flex max-w-6xl items-center gap-8 px-6 py-4">
            <Link to="/" className="text-2xl font-bold text-sky-400">
              {SITE_NAME}
            </Link>
            <nav className="flex gap-6">
              {menu.map((m) => (
                <NavLink
                  key={m.to}
                  to={m.to}
                  end={m.to === "/"}
                  className={({ isActive }) =>
                    isActive
                      ? "font-medium text-sky-400"
                      : "text-slate-400 hover:text-slate-100"
                  }
                >
                  {m.label}
                </NavLink>
              ))}
            </nav>
          </div>
        </header>

        <main className="mx-auto max-w-6xl px-6 py-8">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/stock/:symbol" element={<Stock />} />
            <Route path="/compare" element={<Compare />} />
            <Route path="/dashboard" element={<Placeholder title="داشبورد بازار" />} />
            <Route path="/ai" element={<Placeholder title="تحلیل با هوش مصنوعی" />} />
          </Routes>
        </main>

        <footer className="border-t border-slate-800 py-6 text-center text-sm text-slate-500">
          این سایت یک پروژه‌ی تحلیلی است و توصیه‌ی سرمایه‌گذاری نیست.
        </footer>
      </div>
    </BrowserRouter>
  );
}