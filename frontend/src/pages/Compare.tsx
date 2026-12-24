import { useEffect, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ForecastCard from "../components/ForecastCard";
import { API } from "../config";

type CompareData = {
  a_change_pct: number;
  b_change_pct: number;
  rows: { trade_date: string; a: number; b: number }[];
};

const ranges = [
  { label: "۳ ماه", days: 63 },
  { label: "۱ سال", days: 250 },
  { label: "۵ سال", days: 1250 },
];

const tooltipStyle = { background: "#0E1733", border: "1px solid #22305A" };
const selectStyle =
  "rounded-lg border border-line bg-card px-3 py-2 text-ink outline-none focus:border-brand";

export default function Compare() {
  const [symbols, setSymbols] = useState<string[]>([]);
  const [a, setA] = useState("");
  const [b, setB] = useState("");
  const [days, setDays] = useState(250);
  const [data, setData] = useState<CompareData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch(`${API}/symbols`)
      .then((res) => res.json())
      .then((list) => {
        const names: string[] = list.map((s: { symbol: string }) => s.symbol);
        setSymbols(names);
        setA(names.includes("فولاد") ? "فولاد" : names[0]);
        setB(names.includes("خودرو") ? "خودرو" : names[1]);
      })
      .catch((err) => setError("خطا: " + err.message));
  }, []);

  useEffect(() => {
    if (!a || !b) return;
    setLoading(true);
    setError("");
    fetch(
      `${API}/compare?a=${encodeURIComponent(a)}&b=${encodeURIComponent(b)}&days=${days}`
    )
      .then((res) => {
        if (!res.ok) throw new Error("Server status " + res.status);
        return res.json();
      })
      .then((d) => setData(d))
      .catch((err) => setError("خطا: " + err.message))
      .finally(() => setLoading(false));
  }, [a, b, days]);

  return (
    <div>
      <h1 className="mb-6 text-3xl font-bold">مقایسه‌ی دو نماد</h1>

      <div className="mb-6 flex flex-wrap items-end gap-4">
        <label className="flex flex-col gap-1 text-sm text-muted">
          نماد اول
          <select value={a} onChange={(e) => setA(e.target.value)} className={selectStyle}>
            {symbols.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm text-muted">
          نماد دوم
          <select value={b} onChange={(e) => setB(e.target.value)} className={selectStyle}>
            {symbols.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </label>
        <div className="flex gap-2">
          {ranges.map((r) => (
            <button
              key={r.days}
              onClick={() => setDays(r.days)}
              className={
                days === r.days
                  ? "rounded-lg bg-brand px-4 py-2 font-medium text-page"
                  : "rounded-lg bg-card px-4 py-2 text-muted hover:bg-line"
              }
            >
              {r.label}
            </button>
          ))}
        </div>
      </div>

      {a === b && a !== "" && (
        <p className="mb-4 text-amber-400">دو نماد یکسان انتخاب شده‌اند.</p>
      )}
      {loading && <p className="text-muted">در حال بارگذاری...</p>}
      {error && <p className="text-down">{error}</p>}

      {data && !error && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 gap-4">
            {[
              { name: a, change: data.a_change_pct },
              { name: b, change: data.b_change_pct },
            ].map((item, i) => (
              <div key={i} className="rounded-xl border border-line bg-card p-4">
                <div className="text-sm text-muted">{item.name} در این بازه</div>
                <div
                  dir="ltr"
                  className={`mt-2 text-right text-3xl font-bold ${
                    item.change >= 0 ? "text-up" : "text-down"
                  }`}
                >
                  {item.change > 0 ? "+" : ""}
                  {item.change}%
                </div>
              </div>
            ))}
          </div>

          <div className="rounded-xl border border-line bg-card p-4">
            <h2 className="mb-3 font-bold">رشد یا افت (شروع از ۱۰۰)</h2>
            <div dir="ltr" className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.rows}>
                  <CartesianGrid stroke="#22305A" strokeDasharray="3 3" />
                  <XAxis
                    dataKey="trade_date"
                    tickFormatter={(d) => String(d).slice(0, 7)}
                    minTickGap={50}
                    stroke="#93A3C7"
                  />
                  <YAxis domain={["auto", "auto"]} stroke="#93A3C7" width={50} />
                  <Tooltip
                    labelFormatter={(d) => String(d).slice(0, 10)}
                    contentStyle={tooltipStyle}
                  />
                  <Legend />
                  <ReferenceLine y={100} stroke="#93A3C7" strokeDasharray="4 4" />
                  <Line type="monotone" dataKey="a" name={a} stroke="#4C8DFF" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="b" name={b} stroke="#93A3C7" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
            <p className="mt-2 text-xs text-muted">
              هر دو نماد از ۱۰۰ شروع می‌شوند. نمودار از بازده روزانه‌ی بورس ساخته شده تا افزایش سرمایه آن را خراب نکند، و روزهای با تغییر بیش از ۳۰٪ به‌عنوان مشکوک کنار گذاشته شده‌اند.
            </p>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            <ForecastCard symbol={a} />
            <ForecastCard symbol={b} />
          </div>
        </div>
      )}
    </div>
  );
}