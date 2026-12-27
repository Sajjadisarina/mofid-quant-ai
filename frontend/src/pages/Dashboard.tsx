import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { API } from "../config";

type Mover = { symbol: string; change_pct: number };
type Overview = {
  date: string;
  traded: number;
  positive: number;
  negative: number;
  gainers: Mover[];
  losers: Mover[];
  growth: { trade_date: string; value: number }[];
};

const card = "rounded-xl border border-line bg-card p-4";

function Movers({ title, list, color }: { title: string; list: Mover[]; color: string }) {
  return (
    <div className={card}>
      <h2 className="mb-2 font-bold">{title}</h2>
      {list.map((m) => (
        <div key={m.symbol} className="flex justify-between border-t border-line py-2">
          <Link to={`/stock/${m.symbol}`}>{m.symbol}</Link>
          <span dir="ltr" className={color}>{m.change_pct}%</span>
        </div>
      ))}
    </div>
  );
}

export default function Dashboard() {
  const [data, setData] = useState<Overview | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch(`${API}/overview`)
      .then((res) => {
        if (!res.ok) throw new Error("Server status " + res.status);
        return res.json();
      })
      .then((d) => setData(d))
      .catch((err) => setError("خطا: " + err.message));
  }, []);

  if (error) return <p className="text-down">{error}</p>;
  if (!data) return <p className="text-muted">در حال بارگذاری...</p>;

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">نمای کلی بازار</h1>
      <p className="text-sm text-muted">آخرین روز داده: {data.date}</p>

      <div className="grid grid-cols-3 gap-4">
        <div className={card}>نمادهای معامله‌شده<div className="text-3xl font-bold">{data.traded}</div></div>
        <div className={card}>مثبت<div className="text-3xl font-bold text-up">{data.positive}</div></div>
        <div className={card}>منفی<div className="text-3xl font-bold text-down">{data.negative}</div></div>
      </div>

        <div className={card}>
            <h2 className="font-bold">اگر یک سال پیش ۱۰۰ تومان بین نمادها تقسیم می‌شد</h2>
            <p className="mb-3 mt-1 text-sm text-muted">
                امروزِ داده: حدود {data.growth.at(-1)?.value} تومان. این شاخص رسمی بورس نیست و کارمزد را حساب نمی‌کند.
            </p>
            <div dir="ltr" className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={data.growth}>
                        <CartesianGrid stroke="#22305A"/>
                        <XAxis dataKey="trade_date" tickFormatter={(d) => String(d).slice(0, 7)} minTickGap={50}
                               stroke="#93A3C7"/>
                        <YAxis domain={["auto", "auto"]} stroke="#93A3C7" width={60}/>
                        <Tooltip contentStyle={{background: "#0E1733", border: "1px solid #22305A"}}/>
                        <Line dataKey="value" name="میانگین" stroke="#4C8DFF" strokeWidth={2} dot={false}/>
                    </LineChart>
                </ResponsiveContainer>
            </div>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
            <Movers title="بیشترین رشد" list={data.gainers} color="text-up"/>
            <Movers title="بیشترین افت" list={data.losers} color="text-down"/>
        </div>
    </div>
  );
}