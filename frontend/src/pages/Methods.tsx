const results = [
  ["پیش‌بینی صفر", "0.0464", "—"],
  ["Ridge", "0.0458", "53.4%"],
  ["SimpleRNN", "0.0457", "54.0%"],
  ["XGBoost", "0.0454", "54.4%"],
  ["Random Forest", "0.0453", "55.4%"],
];

const limits = [
  "۶۰ نماد بر اساس اهمیت امروزشان انتخاب شده‌اند (سوگیری بقا).",
  "قیمت‌ها برای افزایش سرمایه تعدیل نشده‌اند.",
  "داده تاریخی است، زنده نیست و شکاف زمانی دارد.",
  "اختلاف مدل‌ها بسیار کم است و جهت را فقط کمی بهتر از شانس حدس می‌زنند.",
  "خروجی‌ها توصیه‌ی سرمایه‌گذاری نیستند.",
];

export default function Methods() {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">روش و محدودیت‌ها</h1>

      <div className="rounded-xl border border-line bg-card p-4">
        <h2 className="mb-2 font-bold">داده و آزمون</h2>
        <p className="text-muted">
          ۶۰ نماد و ۲۰۹٬۶۳۴ ردیف. مدل‌ها روی داده‌ی ۲۰۱۰ تا پیش از ۲۰۲۳-۰۴-۱۷ آموزش دیده‌اند و از ۲۰۲۳-۰۴-۲۴ آزمون شده‌اند.
        </p>
      </div>

      <div className="rounded-xl border border-line bg-card p-4">
        <h2 className="mb-2 font-bold">نتایج تغییر ۵ روزه</h2>
        <table className="w-full text-right">
          <thead className="text-sm text-muted">
            <tr><th className="py-2">مدل</th><th>MAE</th><th>دقت جهت</th></tr>
          </thead>
          <tbody>
            {results.map(([name, mae, accuracy]) => (
              <tr key={name} className="border-t border-line">
                <td className="py-2">{name}</td><td>{mae}</td><td>{accuracy}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="rounded-xl border border-line bg-card p-4">
        <h2 className="mb-2 font-bold">محدودیت‌ها</h2>
        <ul className="list-disc space-y-2 pr-5 text-muted">
          {limits.map((text) => <li key={text}>{text}</li>)}
        </ul>
      </div>
    </div>
  );
}