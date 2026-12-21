import { useEffect, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { API } from "../config";

type Forecast = {
  as_of: string;
  stale: boolean;
  last_price: number;
  predicted_change_pct: number;
  predicted_price: number;
  low_change_pct: number;
  high_change_pct: number;
  low_price: number;
  high_price: number;
};

type PriceRow = { trade_date: string; adj_close: number | null };

type Point = {
  label: string;
  price: number | null;
  mid: number | null;
  low: number | null;
  high: number | null;
};

const tooltipStyle = { background: "#0f172a", border: "1px solid #334155" };

export default function ForecastCard({ symbol }: { symbol: string }) {
  const [forecast, setForecast] = useState<Forecast | null>(null);
  const [prices, setPrices] = useState<PriceRow[]>([]);
  const [message, setMessage] = useState("");

  useEffect(() => {
    const s = encodeURIComponent(symbol);
    setForecast(null);
    setMessage("");
    fetch(`${API}/forecast/${s}`)
      .then((res) => {
        if (!res.ok) throw new Error("not available");
        return res.json();
      })
      .then((data) => setForecast(data))
      .catch(() => setMessage("برای این نماد پیش‌بینی در دسترس نیست."));
    fetch(`${API}/prices/${s}?limit=40`)
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => setPrices(data))
      .catch(() => setPrices([]));
  }, [symbol]);

  if (message) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 text-slate-400">
        {message}
      </div>
    );
  }
  if (!forecast) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 text-slate-400">
        در حال محاسبه‌ی پیش‌بینی...
      </div>
    );
  }

  const up = forecast.predicted_change_pct >= 0;

  // last 40 real prices, then one extra point 5 trading days ahead
  const chartData: Point[] = prices.map((p) => ({
    label: String(p.trade_date).slice(0, 10),
    price: p.adj_close,
    mid: null,
    low: null,
    high: null,
  }));
  if (chartData.length > 0) {
    const last = chartData[chartData.length - 1];
    chartData[chartData.length - 1] = {
      ...last,
      mid: last.price,
      low: last.price,
      high: last.price,
    };
  }
  chartData.push({
    label: "+۵ روز",
    price: null,
    mid: forecast.predicted_price,
    low: forecast.low_price,
    high: forecast.high_price,
  });

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
      <h2 className="font-bold">پیش‌بینی ۵ روز معاملاتی بعد از {forecast.as_of}</h2>

      {forecast.stale && (
        <p className="mt-2 text-sm text-amber-400">
          آخرین داده‌ی این نماد قدیمی است و پیش‌بینی قابل اتکا نیست.
        </p>
      )}

      <div className="mt-4 flex flex-wrap items-end gap-6">
        <div>
          <div className="text-sm text-slate-400">تغییر پیش‌بینی‌شده</div>
          <div
            dir="ltr"
            className={`text-right text-4xl font-bold ${up ? "text-emerald-400" : "text-red-400"}`}
          >
            {forecast.predicted_change_pct > 0 ? "+" : ""}
            {forecast.predicted_change_pct}%
          </div>
        </div>
        <div className="text-sm text-slate-400">
          <div>
            بازه‌ی محتمل: {forecast.low_change_pct}% تا {forecast.high_change_pct}%
          </div>
          <div>
            قیمت پیش‌بینی‌شده: {forecast.predicted_price.toLocaleString("en-US")} ریال
          </div>
        </div>
      </div>

      <div dir="ltr" className="mt-4 h-60">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData}>
            <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" />
            <XAxis
              dataKey="label"
              tickFormatter={(d) => String(d).slice(5)}
              minTickGap={30}
              stroke="#64748b"
            />
            <YAxis domain={["auto", "auto"]} stroke="#64748b" width={70} />
            <Tooltip contentStyle={tooltipStyle} />
            <Line type="monotone" dataKey="price" name="قیمت" stroke="#38bdf8" strokeWidth={2} dot={false} />
            <Line
              type="monotone"
              dataKey="mid"
              name="پیش‌بینی"
              stroke={up ? "#34d399" : "#f87171"}
              strokeWidth={2}
              strokeDasharray="6 4"
              dot={{ r: 4 }}
            />
            <Line type="monotone" dataKey="low" name="کران پایین" stroke="#64748b" strokeDasharray="3 3" dot={false} />
            <Line type="monotone" dataKey="high" name="کران بالا" stroke="#64748b" strokeDasharray="3 3" dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <p className="mt-2 text-xs text-slate-500">
        خط‌چین رنگی پیش‌بینی مدل است و دو خط‌چین خاکستری بازه‌ای است که ۸۰٪ خطاهای گذشته‌ی مدل روی این نماد در آن بوده. مدل فقط تغییر کل ۵ روز را حدس می‌زند، نه مسیر روزانه را. این پیش‌بینی از آخرین داده‌ی موجود است و توصیه‌ی سرمایه‌گذاری نیست.
      </p>
    </div>
  );
}