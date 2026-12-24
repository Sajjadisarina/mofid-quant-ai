import { BrowserRouter, Route, Routes } from "react-router-dom";
import Home from "./pages/Home";
import Stock from "./pages/Stock";
import Compare from "./pages/Compare";
import Watchlist from "./pages/Watchlist";
import Methods from "./pages/Methods";
import Risk from "./pages/Risk";
import Ranking from "./pages/Ranking";
import Dashboard from "./pages/Dashboard";
import Sidebar from "./components/Sidebar";
import TopBar from "./components/TopBar";

function Placeholder({ title }: { title: string }) {
  return (
    <div className="py-20 text-center">
      <h2 className="text-2xl font-bold text-brand">{title}</h2>
      <p className="mt-3 text-muted">این بخش به زودی ساخته می‌شود.</p>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="flex min-h-screen bg-page text-ink">
        <Sidebar />

        <div className="flex min-w-0 flex-1 flex-col">
          <TopBar />

          <main className="mx-auto w-full max-w-6xl flex-1 px-6 py-8">
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/stock/:symbol" element={<Stock />} />
              <Route path="/compare" element={<Compare />} />
              <Route path="/watchlist" element={<Watchlist />} />
              <Route path="/methods" element={<Methods />} />
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/ranking" element={<Ranking />} />
              <Route path="/risk" element={<Risk />} />
              <Route path="/ai" element={<Placeholder title="دستیار هوشمند" />} />
            </Routes>
          </main>

          <footer className="border-t border-line py-6 text-center text-sm text-muted">
            این سایت یک پروژه‌ی تحلیلی است و توصیه‌ی سرمایه‌گذاری نیست.
          </footer>
        </div>
      </div>
    </BrowserRouter>
  );
}