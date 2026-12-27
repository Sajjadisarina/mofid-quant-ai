import { useEffect, useState } from "react";
import { CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { API } from "../config";

type Data = {
  twin: null | {
    matches: number;
    up: number;
    median_pct: number;
    normal_up_pct: number;
    current: number[];
    twins: { symbol: string; date: string; path: number[] }[];
  };
  fingerprint: null | {
    title: string;
    count: number;
    up_pct: number | null;
    median_pct: number | null;
    today: boolean;
  }[];
};

const colors = ["#FB923C", "#F472B6", "#3CCB8F", "#A78BFA", "#FF6B6B"];
// day 20 is today: show days as "before" and "after" today
const dayName = (day: number) => {
  if (day === 20) return "امروز";
  const n = Math.abs(day - 20).toLocaleString("fa-IR");
  return day < 20 ? `${n} روز قبل` : `${n} روز بعد`;
};
const card = "rounded-xl border border-line bg-card p-4";

export default function Insights({ symbol }: { symbol: string }) {
  const [data, setData] = useState<Data | null>(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    setData(null);
    setMessage("در حال جست‌وجوی تاریخ بازار...");
    fetch(`${API}/insights/${encodeURIComponent(symbol)}`)
      .then((res) => {
        if (!res.ok) throw new Error("Server status " + res.status);
        return res.json();
      })
      .then((d) => { setData(d); setMessage(""); })
      .catch((err) => setMessage("تحلیل تاریخی در دسترس نیست: " + err.message));
  }, [symbol]);

  if (!data) return <p className="mb-6 text-muted">{message}</p>;

  const { twin, fingerprint } = data;
  // one row per day: day 0 to 25
  const chart = twin
    ? twin.twins[0].path.map((_, day) => {
        const row: Record<string, number> = { day };
        if (day < twin.current.length) row.now = twin.current[day];
        twin.twins.forEach((t, i) => (row["t" + i] = t.path[day]));
        return row;
      })
    : [];

  return (
    <div className="mb-6 space-y-6">
      {twin && (
        <div className={card}>
          <h2 className="font-bold text-ai">دوقلوی تاریخی</h2>
          <p className="mt-2">
            در {twin.matches} دوره‌ی شبیه به ۲۰ روز اخیر این سهم، {twin.up} بار قیمت ۵ روز بعد بالاتر بود.
            تغییر میانه: <span dir="ltr">{twin.median_pct}%</span>
          </p>
          <p className="text-sm text-muted">
            برای مقایسه: در همه‌ی دوره‌ها {twin.normal_up_pct}٪ مواقع قیمت بالا رفته است.
          </p>
          <div dir="ltr" className="mt-3 h-80">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chart}>
                <CartesianGrid stroke="#22305A" />
                <XAxis dataKey="day" ticks={[0, 5, 10, 15, 20, 25]} tickFormatter={dayName} stroke="#93A3C7" />
                <YAxis domain={["auto", "auto"]} stroke="#93A3C7" width={50} />
                <Tooltip labelFormatter={(day) => dayName(Number(day))} contentStyle={{ background: "#0E1733", border: "1px solid #22305A" }} />
                <Legend />
                <ReferenceLine x={20} stroke="#D9B45B" strokeDasharray="4 4" label={{ value: "امروز", fill: "#D9B45B", position: "insideTopLeft" }} />
                {twin.twins.map((t, i) => (
                  <Line key={i} dataKey={"t" + i} name={`${t.symbol} ${t.date.slice(0, 7)}`} stroke={colors[i]} strokeWidth={1.5} dot={false} />
                ))}
                <Line dataKey="now" name="همین سهم (۲۰ روز اخیر)" stroke="#4C8DFF" strokeWidth={4} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-2 text-xs text-muted">
            همه‌ی خط‌ها از عدد ۱۰۰ شروع می‌شوند (مثلاً ۱۱۰ یعنی ۱۰٪ رشد). خط آبی همین سهم است و در «امروز» تمام می‌شود. بقیه، دوره‌های مشابه گذشته‌اند و سمت راستِ خط طلایی نشان می‌دهد ۵ روز معاملاتی بعدِ آن‌ها چه شد. این آمار گذشته است، نه پیش‌بینی.
          </p>
        </div>
      )}

      {fingerprint && (
        <div className={card}>
          <h2 className="mb-2 font-bold text-ai">اثر انگشت سهم: ۵ روز بعد از هر اتفاق</h2>
          <table className="w-full text-right">
            <thead className="text-sm text-muted">
              <tr><th className="py-2">اتفاق</th><th>تعداد</th><th>درصد مواقع رشد</th><th>تغییر میانه</th></tr>
            </thead>
            <tbody>
              {fingerprint.map((e) => (
                <tr key={e.title} className="border-t border-line">
                  <td className="py-2">
                    {e.title}
                    {e.today && e.title !== fingerprint[0].title && <span className="ms-2 text-ai">● آخرین روز</span>}
                  </td>
                  <td>{e.count}</td>
                  <td>{e.up_pct === null ? "—" : `${e.up_pct}٪`}</td>
                  <td dir="ltr" className="text-right">{e.median_pct === null ? "—" : `${e.median_pct}%`}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-2 text-xs text-muted">وقتی تعداد کم است (مثلاً زیر ۳۰)، به درصد تکیه نکن.</p>
        </div>
      )}
    </div>
  );
}