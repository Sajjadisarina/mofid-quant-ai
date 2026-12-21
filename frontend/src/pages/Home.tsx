import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { API } from "../config";

type StockInfo = {
  symbol: string;
  first_date: string;
  last_date: string;
  rows_count: number;
};

export default function Home() {
  const [stocks, setStocks] = useState<StockInfo[]>([]);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    fetch(`${API}/symbols`)
      .then((res) => {
        if (!res.ok) throw new Error("Server status " + res.status);
        return res.json();
      })
      .then((data) => setStocks(data))
      .catch((err) => setError("خطا: " + err.message));
  }, []);

  const shown = stocks.filter((s) => s.symbol.includes(search));
  const lastDate = stocks.reduce((a, s) => (s.last_date > a ? s.last_date : a), "");

  return (
    <div>
      <div className="mb-8 text-center">
        <h1 className="text-3xl font-bold">نماد مورد نظرت را جستجو کن</h1>
        {stocks.length > 0 && (
          <p className="mt-2 text-slate-400">
            روند قیمت، حجم معاملات و پیش‌بینی ۵ روزه‌ی {stocks.length} نماد
          </p>
        )}
        {lastDate && (
          <p className="mt-1 text-sm text-slate-500">
            آخرین داده‌ی موجود: {lastDate.slice(0, 10)} (داده‌ی تاریخی، نه زنده)
          </p>
        )}
      </div>

      <input
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        placeholder="جستجوی نماد..."
        className="mb-6 w-full rounded-xl border border-slate-700 bg-slate-900 px-4 py-3 outline-none focus:border-sky-500"
      />

      {error && <p className="mb-4 text-red-400">{error}</p>}

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
        {shown.map((s) => (
          <Link
            key={s.symbol}
            to={`/stock/${s.symbol}`}
            className="rounded-xl border border-slate-800 bg-slate-900 p-4 transition hover:border-sky-500 hover:bg-slate-800"
          >
            <div className="text-xl font-bold text-sky-300">{s.symbol}</div>
            <div className="mt-2 text-sm text-slate-400">
              داده از {s.first_date.slice(0, 4)}
            </div>
            <div className="text-sm text-slate-500">{s.rows_count} روز معاملاتی</div>
          </Link>
        ))}
      </div>
    </div>
  );
}