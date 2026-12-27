import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { API } from "../config";
import ForecastCard from "../components/ForecastCard";
import Insights from "../components/Insights";
type PriceRow = {
  trade_date: string;
  adj_close: number | null;
  volume: number | null;
};

type PredRow = {
  trade_date: string;
  predicted_change_pct: number;
  actual_change_pct: number;
};

type Risk = {
  days_used: number;
  daily_volatility_pct: number;
  annual_volatility_pct: number;
  total_return_pct: number;
  max_drawdown_pct: number;
};

const ranges = [
  { label: "۳ ماه", days: 63 },
  { label: "۱ سال", days: 250 },
  { label: "۵ سال", days: 1250 },
  { label: "همه", days: 6000 },
];

const tooltipStyle = { background: "#0E1733", border: "1px solid #22305A" };

function InfoCard({
  title,
  value,
  color = "text-ink",
}: {
  title: string;
  value: string;
  color?: string;
}) {
  return (
    <div className="rounded-xl border border-line bg-card p-4">
      <div className="text-sm text-muted">{title}</div>
      <div dir="ltr" className={`mt-2 text-right text-2xl font-bold ${color}`}>
        {value}
      </div>
    </div>
  );
}

export default function Stock() {
  const { symbol } = useParams();
  const [days, setDays] = useState(250);
  const [rows, setRows] = useState<PriceRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [risk, setRisk] = useState<Risk | null>(null);
  const [preds, setPreds] = useState<PredRow[]>([]);

  useEffect(() => {
    setLoading(true);
    setError("");
    fetch(`${API}/prices/${encodeURIComponent(symbol ?? "")}?limit=${days}`)
      .then((res) => {
        if (!res.ok) throw new Error("Server status " + res.status);
        return res.json();
      })
      .then((data) => setRows(data))
      .catch((err) => setError("خطا: " + err.message))
      .finally(() => setLoading(false));
  }, [symbol, days]);

  useEffect(() => {
    const s = encodeURIComponent(symbol ?? "");
    fetch(`${API}/risk/${s}`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => setRisk(data))
      .catch(() => setRisk(null));
    fetch(`${API}/predictions/${s}?limit=120`)
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => setPreds(data))
      .catch(() => setPreds([]));
  }, [symbol]);

  return (
    <div>
      <Link to="/" className="text-sm text-muted hover:text-brand">
        ← بازگشت به نمادها
      </Link>

      <div className="mt-4 mb-6 flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-bold text-brand">{symbol}</h1>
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

      {risk && (
        <div className="mb-6">
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <InfoCard title="نوسان روزانه" value={`${risk.daily_volatility_pct}%`} />
            <InfoCard title="نوسان سالانه" value={`${risk.annual_volatility_pct}%`} />
            <InfoCard
              title="بازده کل"
              value={`${risk.total_return_pct}%`}
              color={risk.total_return_pct >= 0 ? "text-up" : "text-down"}
            />
            <InfoCard
              title="بیشترین افت از قله"
              value={`${risk.max_drawdown_pct}%`}
              color="text-down"
            />
          </div>
          <p className="mt-2 text-xs text-muted">
            بر اساس {risk.days_used} روز معاملاتی اخیر
          </p>
        </div>
      )}

      {loading && <p className="text-muted">در حال بارگذاری...</p>}
      {error && <p className="text-down">{error}</p>}
            {symbol && (
        <div className="mb-6">
          <ForecastCard symbol={symbol} />
        </div>
      )}

      {symbol && <Insights symbol={symbol} />}

      {!loading && !error && (
        <div className="space-y-6">
          <div className="rounded-xl border border-line bg-card p-4">
            <h2 className="mb-3 font-bold">روند قیمت پایانی (ریال)</h2>
            <div dir="ltr" className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={rows}>
                  <CartesianGrid stroke="#22305A" strokeDasharray="3 3" />
                  <XAxis
                    dataKey="trade_date"
                    tickFormatter={(d) => String(d).slice(0, 7)}
                    minTickGap={50}
                    stroke="#93A3C7"
                  />
                  <YAxis domain={["auto", "auto"]} stroke="#93A3C7" width={70} />
                  <Tooltip
                    labelFormatter={(d) => String(d).slice(0, 10)}
                    contentStyle={tooltipStyle}
                  />
                  <Line
                    type="monotone"
                    dataKey="adj_close"
                    name="قیمت پایانی"
                    stroke="#4C8DFF"
                    strokeWidth={2}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
            <p className="mt-2 text-xs text-muted">
              قیمت‌ها برای افزایش سرمایه تعدیل نشده‌اند و ممکن است جهش‌های ناگهانی نمودار از همین‌جا باشد.
            </p>
          </div>

          <div className="rounded-xl border border-line bg-card p-4">
            <h2 className="mb-3 font-bold">حجم معاملات (میلیون سهم)</h2>
            <div dir="ltr" className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={rows}>
                  <CartesianGrid stroke="#22305A" strokeDasharray="3 3" />
                  <XAxis
                    dataKey="trade_date"
                    tickFormatter={(d) => String(d).slice(0, 7)}
                    minTickGap={50}
                    stroke="#93A3C7"
                  />
                  <YAxis
                    tickFormatter={(v) => (Number(v) / 1e6).toFixed(0)}
                    stroke="#93A3C7"
                    width={50}
                  />
                  <Tooltip
                    labelFormatter={(d) => String(d).slice(0, 10)}
                    contentStyle={tooltipStyle}
                  />
                  <Bar dataKey="volume" name="حجم" fill="#4C8DFF" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {preds.length > 0 && (
            <div className="rounded-xl border border-line bg-card p-4">
              <h2 className="mb-1 font-bold">پیش‌بینی مدل در برابر تغییر واقعی ۵ روزه (٪)</h2>
              <p className="mb-3 text-xs text-muted">
                روزهایی که مدل قبلاً ندیده بود (از آوریل ۲۰۲۳ به بعد)
              </p>
              <div dir="ltr" className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={preds}>
                    <CartesianGrid stroke="#22305A" strokeDasharray="3 3" />
                    <XAxis
                      dataKey="trade_date"
                      tickFormatter={(d) => String(d).slice(0, 7)}
                      minTickGap={50}
                      stroke="#93A3C7"
                    />
                    <YAxis stroke="#93A3C7" width={50} />
                    <Tooltip
                      labelFormatter={(d) => String(d).slice(0, 10)}
                      contentStyle={tooltipStyle}
                    />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="actual_change_pct"
                      name="تغییر واقعی"
                      stroke="#4C8DFF"
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="predicted_change_pct"
                      name="پیش‌بینی مدل"
                      stroke="#D9B45B"
                      strokeWidth={2}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <p className="mt-2 text-xs text-muted">
                این نمودار درصد تغییر است، نه قیمت. مدل محتاط است و معمولاً تغییرها را خیلی کوچک‌تر از واقعیت پیش‌بینی می‌کند. جهت را فقط کمی بهتر از شانس حدس می‌زند. توصیه‌ی سرمایه‌گذاری نیست.
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}