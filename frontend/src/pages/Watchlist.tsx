import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { API } from "../config";

type Item = { symbol: string; price: number | null; change: number | null };

export default function Watchlist() {
  const [symbols, setSymbols] = useState<string[]>([]);
  const [saved, setSaved] = useState<string[]>(() =>
    JSON.parse(localStorage.getItem("watchlist") ?? "[]")
  );
  const [items, setItems] = useState<Item[]>([]);

  useEffect(() => {
    fetch(`${API}/symbols`)
      .then((res) => res.json())
      .then((list) => setSymbols(list.map((s: { symbol: string }) => s.symbol)))
      .catch(() => setSymbols([]));
  }, []);

  useEffect(() => {
    localStorage.setItem("watchlist", JSON.stringify(saved));

    async function load() {
      const result: Item[] = [];
      for (const symbol of saved) {
        const item: Item = { symbol, price: null, change: null };
        try {
          const s = encodeURIComponent(symbol);
          const priceRes = await fetch(`${API}/prices/${s}?limit=1`);
          if (priceRes.ok) item.price = (await priceRes.json())[0]?.adj_close ?? null;
          const forecastRes = await fetch(`${API}/forecast/${s}`);
          if (forecastRes.ok) item.change = (await forecastRes.json()).predicted_change_pct;
        } catch {
          // اگر سرور خطا داد، جای عدد خط تیره می‌ماند
        }
        result.push(item);
      }
      setItems(result);
    }
    load();
  }, [saved]);

  function add(symbol: string) {
    if (symbol && !saved.includes(symbol)) setSaved([...saved, symbol]);
  }

  return (
    <div>
      <h1 className="mb-2 text-3xl font-bold">دیده‌بان</h1>
      <p className="mb-6 text-sm text-muted">فهرست فقط در همین مرورگر ذخیره می‌شود.</p>

      <select
        value=""
        onChange={(e) => add(e.target.value)}
        className="mb-6 rounded-lg border border-line bg-card px-3 py-2"
      >
        <option value="">افزودن نماد…</option>
        {symbols.map((s) => (
          <option key={s} value={s}>{s}</option>
        ))}
      </select>

      {saved.length === 0 ? (
        <p className="text-muted">هنوز نمادی اضافه نکرده‌ای.</p>
      ) : (
        <div className="rounded-xl border border-line bg-card p-4">
          <table className="w-full text-right">
            <thead className="text-sm text-muted">
              <tr>
                <th className="py-2">نماد</th>
                <th>آخرین قیمت (ریال)</th>
                <th>پیش‌بینی ۵ روزه</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.symbol} className="border-t border-line">
                  <td className="py-3">
                    <Link to={`/stock/${item.symbol}`} className="font-bold text-brand">
                      {item.symbol}
                    </Link>
                  </td>
                  <td>{item.price?.toLocaleString("fa-IR") ?? "—"}</td>
                  <td dir="ltr" className="text-right text-ai">
                    {item.change === null ? "—" : `${item.change}%`}
                  </td>
                  <td>
                    <button
                      onClick={() => setSaved(saved.filter((s) => s !== item.symbol))}
                      className="text-down"
                    >
                      حذف
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}