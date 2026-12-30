import { BrowserRouter, Route, Routes } from "react-router-dom";
import Home from "./pages/Home";
import Stock from "./pages/Stock";
import Compare from "./pages/Compare";
import Watchlist from "./pages/Watchlist";
import Methods from "./pages/Methods";
import Risk from "./pages/Risk";
import Ranking from "./pages/Ranking";
import Dashboard from "./pages/Dashboard";
import Live from "./pages/Live";
import Report from "./pages/Report";
import Sidebar from "./components/Sidebar";
import TopBar from "./components/TopBar";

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
              <Route path="/risk" element={<Risk />} />
              <Route path="/ranking" element={<Ranking />} />
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/live" element={<Live />} />
              <Route path="/report" element={<Report />} />
              <Route path="/ai" element={<p className="text-muted">دستیار هوشمند به زودی ساخته می‌شود.</p>} />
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