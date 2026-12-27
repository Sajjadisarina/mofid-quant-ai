import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { API } from "../config";

type SymbolInfo = { symbol: string; last_date: string };

export default function TopBar() {
  const [symbols, setSymbols] = useState<SymbolInfo[]>([]);
  const [text, setText] = useState("");
  const { pathname } = useLocation();

  useEffect(() => {
    fetch(`${API}/symbols`)
      .then((res) => res.json())
      .then((data) => setSymbols(data))
      .catch(() => setSymbols([]));
  }, []);

  const showSearch = pathname === "/dashboard" || pathname.startsWith("/stock/");
  const matches = text ? symbols.filter((s) => s.symbol.includes(text)).slice(0, 6) : [];
  const lastDate = symbols.map((s) => s.last_date).sort().at(-1);

  return (
    <header className="flex items-center gap-4 border-b border-line px-6 py-3">
      {showSearch && (
        <div className="relative w-80">
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="جست‌وجوی نماد…"
            className="w-full rounded-lg border border-line bg-card px-4 py-2 text-ink"
          />
          {matches.length > 0 && (
            <div className="absolute z-10 mt-1 w-full rounded-lg border border-line bg-card">
              {matches.map((s) => (
                <Link
                  key={s.symbol}
                  to={`/stock/${s.symbol}`}
                  onClick={() => setText("")}
                  className="block px-4 py-2 hover:bg-line"
                >
                  {s.symbol}
                </Link>
              ))}
            </div>
          )}
        </div>
      )}

      {lastDate && pathname !== "/live" && (
        <span className="ms-auto rounded-full border border-line px-3 py-1 text-sm text-muted">
          داده تا {new Date(lastDate).toLocaleDateString("fa-IR", { dateStyle: "long" })}، تاریخی و غیرزنده
        </span>
      )}
    </header>
  );
}