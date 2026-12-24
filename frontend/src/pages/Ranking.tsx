import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { API } from "../config";

type Row = {
  symbol: string;
  score: number;
  model_score: number;
  momentum_score: number;
  calm_score: number;
  liquidity_score: number;
};

export default function Ranking() {
  const [rows, setRows] = useState<Row[]>([]);
  const [message, setMessage] = useState("در حال بارگذاری...");

  useEffect(() => {
    fetch(`${API}/ranking`)
      .then((res) => {
        if (!res.ok) throw new Error("Server status " + res.status);
        return res.json();
      })
      .then((data) => { setRows(data); setMessage(""); })
      .catch((err) => setMessage("خطا: " + err.message));
  }, []);

  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-bold">رتبه‌بندی هوشمند</h1>
      <div className="rounded-xl border border-line bg-card p-4 text-sm">
        <p className="text-ai">امتیاز = ۴۰٪ مدل + ۳۰٪ مومنتوم ۲۰ روزه + ۲۰٪ نوسان کمتر + ۱۰٪ نقدشوندگی</p>
        <p className="mt-2 text-muted">
          هر بخش، جایگاه نماد بین بقیه از ۰ تا ۱۰۰ است. وزن‌ها آزمایشی‌اند و اعتبارسنجی نشده‌اند. توصیه‌ی سرمایه‌گذاری نیست.
        </p>
      </div>
      {message && <p className="text-muted">{message}</p>}
      <div className="overflow-x-auto rounded-xl border border-line bg-card p-4">
        <table className="w-full text-right">
          <thead className="text-sm text-muted">
            <tr>
              <th className="py-2">رتبه</th><th>نماد</th><th>امتیاز</th><th>مدل</th>
              <th>مومنتوم</th><th>آرامش</th><th>نقدشوندگی</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={r.symbol} className="border-t border-line">
                <td className="py-2">{i + 1}</td>
                <td><Link to={`/stock/${r.symbol}`} className="text-brand">{r.symbol}</Link></td>
                <td className="font-bold text-ai">{r.score}</td>
                <td>{r.model_score}</td>
                <td>{r.momentum_score}</td>
                <td>{r.calm_score}</td>
                <td>{r.liquidity_score}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}