import { useEffect, useState } from "react";
import { API } from "../config";

type Data = { date: string; facts: string[]; interpretation: string[] };

export default function Report() {
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch(`${API}/report`)
      .then((res) => {
        if (!res.ok) throw new Error("Server status " + res.status);
        return res.json();
      })
      .then((d) => setData(d))
      .catch((err) => setError("خطا: " + err.message));
  }, []);

  if (error) return <p className="text-down">{error}</p>;
  if (!data) return <p className="text-muted">در حال آماده‌سازی گزارش...</p>;

  const date = new Date(data.date).toLocaleDateString("fa-IR", { dateStyle: "full" });
  const blocks = [
    { title: "واقعیت‌ها (از داده)", items: data.facts },
    { title: "برداشت (با قاعده‌ی ساده)", items: data.interpretation },
  ];

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">گزارش روزانه</h1>
      <p className="text-muted">{date}</p>
      {blocks.map((b) => (
        <div key={b.title} className="rounded-xl border border-line bg-card p-5">
          <h2 className="mb-3 font-bold">{b.title}</h2>
          <ul className="list-disc space-y-3 pr-5">
            {b.items.map((item) => <li key={item}>{item}</li>)}
          </ul>
        </div>
      ))}
      <p className="text-xs text-muted">فقط نمادهای همین سایت، نه کل بازار. توصیه‌ی سرمایه‌گذاری نیست.</p>
    </div>
  );
}