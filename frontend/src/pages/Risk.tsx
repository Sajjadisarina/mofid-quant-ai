import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CartesianGrid, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";
import { API } from "../config";

type Row = {
  symbol: string;
  to: string;
  annual_volatility_pct: number;
  total_return_pct: number;
  max_drawdown_pct: number;
  var_95_pct: number;
};

export default function Risk() {
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch(`${API}/risk-table?days=250`)
      .then((res) => {
        if (!res.ok) throw new Error("Server status " + res.status);
        return res.json();
      })
      .then((data) => setRows(data))
      .catch((err) => setError("خطا: " + err.message));
  }, []);

  if (error) return <p className="text-down">{error}</p>;
  if (rows.length === 0) return <p className="text-muted">در حال بارگذاری...</p>;

  const sorted = [...rows].sort((a, b) => b.annual_volatility_pct - a.annual_volatility_pct);

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">آزمایشگاه ریسک</h1>
      <p className="text-sm text-muted">۲۵۰ روز معاملاتی آخرِ هر نماد. داده تاریخی است.</p>

      <div className="rounded-xl border border-line bg-card p-4">
        <h2 className="mb-3 font-bold">ریسک در برابر بازده</h2>
        <div dir="ltr" className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <ScatterChart>
              <CartesianGrid stroke="#22305A" />
              <XAxis type="number" dataKey="annual_volatility_pct" name="نوسان سالانه" unit="%" stroke="#93A3C7" domain={["auto", "auto"]} />
              <YAxis type="number" dataKey="total_return_pct" name="بازده" unit="%" stroke="#93A3C7" width={70} />
              <Tooltip
                content={({ payload }) => {
                  const p = payload?.[0]?.payload as Row | undefined;
                  return p ? (
                    <div className="rounded-lg border border-line bg-card p-2 text-sm">
                      {p.symbol}: نوسان {p.annual_volatility_pct}%، بازده {p.total_return_pct}%
                    </div>
                  ) : null;
                }}
              />
              <Scatter data={rows} fill="#4C8DFF" />
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="overflow-x-auto rounded-xl border border-line bg-card p-4">
        <table className="w-full text-right">
          <thead className="text-sm text-muted">
            <tr>
              <th className="py-2">نماد</th>
              <th>نوسان سالانه</th>
              <th>بیشترین افت</th>
              <th>VaR یک‌روزه ۹۵٪</th>
              <th>بازده دوره</th>
              <th>آخرین داده</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((r) => (
              <tr key={r.symbol} className="border-t border-line">
                <td className="py-2">
                  <Link to={`/stock/${r.symbol}`} className="text-brand">{r.symbol}</Link>
                </td>
                <td>{r.annual_volatility_pct}%</td>
                <td className="text-down">{r.max_drawdown_pct}%</td>
                <td className="text-down">{r.var_95_pct}%</td>
                <td className={r.total_return_pct >= 0 ? "text-up" : "text-down"}>{r.total_return_pct}%</td>
                <td className="text-muted">{r.to}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-3 text-xs text-muted">
          VaR تاریخی ۹۵٪: در ۵٪ بدترین روزهای این دوره، بازده روزانه از این عدد بدتر بوده است.
        </p>
      </div>
    </div>
  );
}