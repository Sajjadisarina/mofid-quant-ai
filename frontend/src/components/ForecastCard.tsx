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
  days: { price: number }[];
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

const tooltipStyle = { background: "#0E1733", border: "1px solid #22305A" };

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
    fetch(`${API}/prices/${s}?limit=15`)
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => setPrices(data))
      .catch(() => setPrices([]));
  }, [symbol]);

  if (message) {
    return (
      <div className="rounded-xl border border-line bg-card p-4 text-muted">
        {message}
      </div>
    );
  }
  if (!forecast) {
    return (
      <div className="rounded-xl border border-line bg-card p-4 text-muted">
        در حال محاسبه‌ی پیش‌بینی...
      </div>
    );
  }

  const up = forecast.predicted_change_pct >= 0;

  // 15 real prices, then 5 days ahead
  const chartData: Point[] = prices.map((p) => ({
    label: String(p.trade_date).slice(5, 10),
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
  // هر روز مدل جدا دارد؛ اگر مدل‌های روزانه نباشند، مسیر تقریبی رسم می‌شود
  const names = ["روز ۱", "روز ۲", "روز ۳", "روز ۴", "روز ۵"];
  const start = forecast.last_price;
  names.forEach((name, i) => {
    const step = (i + 1) / 5;
    chartData.push({
      label: name,
      price: null,
      mid: forecast.days[i]?.price ?? Math.round(start + (forecast.predicted_price - start) * step),
      low: i === 4 ? forecast.low_price : null,
      high: i === 4 ? forecast.high_price : null,
    });
  });

  return (
    <div className="rounded-xl border border-line bg-card p-4">
      <h2 className="font-bold">پیش‌بینی ۵ روز معاملاتی بعد از {forecast.as_of}</h2>

      {forecast.stale && (
        <p className="mt-2 text-sm text-amber-400">
          آخرین داده‌ی این نماد قدیمی است و پیش‌بینی قابل اتکا نیست.
        </p>
      )}

      <div className="mt-4 flex flex-wrap items-end gap-6">
        <div>
          <div className="text-sm text-muted">تغییر پیش‌بینی‌شده</div>
          <div
            dir="ltr"
            className={`text-right text-4xl font-bold ${up ? "text-up" : "text-down"}`}
          >
            {forecast.predicted_change_pct > 0 ? "+" : ""}
            {forecast.predicted_change_pct}%
          </div>
        </div>
        <div className="text-sm text-muted">
          <div>
            بازه‌ی محتمل: {forecast.low_change_pct}% تا {forecast.high_change_pct}%
          </div>
          <div>
            قیمت پیش‌بینی‌شده: {forecast.predicted_price.toLocaleString("en-US")} ریال
          </div>
        </div>
      </div>

      <div dir="ltr" className="mt-4 h-96">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData}>
            <CartesianGrid stroke="#22305A" strokeDasharray="3 3" />
            <XAxis
              dataKey="label"
              minTickGap={5}
              stroke="#93A3C7"
            />
            <YAxis domain={["auto", "auto"]} stroke="#93A3C7" width={70} />
            <Tooltip contentStyle={tooltipStyle} />
            <Line type="monotone" dataKey="price" name="قیمت" stroke="#4C8DFF" strokeWidth={2} dot={false} />
            <Line
              type="monotone"
              dataKey="mid"
              name={forecast.days.length ? "پیش‌بینی" : "مسیر تقریبی"}
              stroke="#D9B45B"
              strokeWidth={2}
              strokeDasharray="6 4"
              dot={{ r: 5 }}
              activeDot={{ r: 8 }}
              connectNulls
            />
            <Line type="monotone" dataKey="low" name="کران پایین روز ۵" stroke="#93A3C7" dot={{ r: 4 }} />
            <Line type="monotone" dataKey="high" name="کران بالا روز ۵" stroke="#93A3C7" dot={{ r: 4 }} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <p className="mt-2 text-xs text-muted">
        {forecast.days.length ? "هر روز با مدل جداگانه پیش‌بینی شده و خطای آن کم نیست. " : "نقطه‌های روز ۱ تا ۴ مسیر تقریبی‌اند، نه پیش‌بینی روزانه. "}دو نقطه‌ی خاکستری بازه‌ی ۸۰٪ خطاهای گذشته برای روز پنجم است. توصیه‌ی سرمایه‌گذاری نیست.
      </p>
    </div>
  );
}