import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { API } from "../config";

type Row = {
  symbol: string;
  status: string;
  last_price: number | null;
  closing_price: number | null;
  change_pct: number | null;
  volume: number | null;
  value: number | null;
  ind_buy_volume: number | null;
  ind_sell_volume: number | null;
  trade_time: string | null;
};

type LiveData = { collected_at: string; stale: boolean; rows: Row[] };

const card = "rounded-xl border border-line bg-card p-4";
const num = (x: number | null) => (x === null ? "—" : x.toLocaleString("fa-IR"));

export default function Live() {
  const [data, setData] = useState<LiveData | null>(null);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");

  useEffect(() => {
    function load() {
      fetch(`${API}/live`)
        .then((res) => {
          if (!res.ok) throw new Error("Server status " + res.status);
          return res.json();
        })
        .then((d) => { setData(d); setError(""); })
        .catch((err) => setError("خطا در دریافت آمار: " + err.message));
    }
    load();
    const timer = setInterval(load, 30000); // every 30 seconds
    return () => clearInterval(timer);
  }, []);

  if (!data) {
    return <p className={error ? "text-down" : "text-muted"}>{error || "در حال بارگذاری..."}</p>;
  }

  const active = data.rows.filter((r) => r.status === "active");
  const positive = active.filter((r) => (r.change_pct ?? 0) > 0).length;
  const negative = active.filter((r) => (r.change_pct ?? 0) < 0).length;

  // biggest rise first, stopped symbols at the end
  const shown = data.rows
    .filter((r) => r.symbol.includes(search))
    .sort((a, b) => (b.change_pct ?? -999) - (a.change_pct ?? -999));

  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-bold">بازار لحظه‌ای</h1>
      <p className="text-sm text-muted">
        آخرین دریافت: {new Date(data.collected_at).toLocaleString("fa-IR")}
        {" · "}خارج از ساعت بازار، همان آمار آخرین معاملات نمایش داده می‌شود.
      </p>

      {error && <p className="text-down">{error} (اعداد زیر قدیمی‌اند)</p>}
      {data.stale && (
        <p className="rounded-lg border border-ai p-3 text-ai">
          بیش از ۳ دقیقه است آمار تازه‌ای ثبت نشده. اجرای live_collector را بررسی کن.
        </p>
      )}

      <div className="grid grid-cols-3 gap-4">
        <div className={card}>مثبت<div className="text-3xl font-bold text-up">{num(positive)}</div></div>
        <div className={card}>منفی<div className="text-3xl font-bold text-down">{num(negative)}</div></div>
        <div className={card}>متوقف یا ناموجود<div className="text-3xl font-bold">{num(data.rows.length - active.length)}</div></div>
      </div>

      <input
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        placeholder="جست‌وجوی نماد..."
        className="w-72 rounded-lg border border-line bg-card px-4 py-2"
      />

      <div className="overflow-x-auto rounded-xl border border-line bg-card p-4">
        <table className="w-full whitespace-nowrap text-right">
          <thead className="text-sm text-muted">
            <tr>
              <th className="py-2">نماد</th><th>آخرین قیمت</th><th>پایانی</th><th>تغییر</th>
              <th>حجم</th><th>ارزش (میلیارد ریال)</th><th>خالص حقیقی (سهم)</th><th>آخرین معامله</th>
            </tr>
          </thead>
          <tbody>
            {shown.map((r) => {
              const net = r.ind_buy_volume === null || r.ind_sell_volume === null
                ? null : r.ind_buy_volume - r.ind_sell_volume;
              return (
                <tr key={r.symbol} className="border-t border-line">
                  <td className="py-2">
                    <Link to={`/stock/${r.symbol}`} className="text-brand">{r.symbol}</Link>
                  </td>
                  {r.status !== "active" ? (
                    <td colSpan={7} className="text-muted">متوقف یا ناموجود</td>
                  ) : (
                    <>
                      <td>{num(r.last_price)}</td>
                      <td>{num(r.closing_price)}</td>
                      <td dir="ltr" className={`text-right ${(r.change_pct ?? 0) >= 0 ? "text-up" : "text-down"}`}>
                        {r.change_pct === null ? "—" : `${r.change_pct}%`}
                      </td>
                      <td>{num(r.volume)}</td>
                      <td>{num(r.value === null ? null : Math.round(r.value / 1e9))}</td>
                      <td dir="ltr" className="text-right">{num(net)}</td>
                      <td>{r.trade_time ?? "—"}</td>
                    </>
                  )}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}