import { NavLink } from "react-router-dom";
import { SITE_NAME } from "../config";

const links = [
  { to: "/dashboard", label: "نمای کلی" },
  { to: "/report", label: "گزارش روزانه" },
  { to: "/live", label: "بازار لحظه‌ای" },
  { to: "/", label: "نمادها و تحلیل" },
  { to: "/compare", label: "مقایسه" },
  { to: "/ranking", label: "رتبه‌بندی هوشمند" },
  { to: "/risk", label: "آزمایشگاه ریسک" },
  { to: "/ai", label: "دستیار هوشمند" },
  { to: "/watchlist", label: "دیده‌بان" },
  { to: "/methods", label: "روش و محدودیت‌ها" },
];

export default function Sidebar() {
  return (
    <nav className="w-56 shrink-0 min-h-screen bg-card border-l border-line p-4">
      <div className="text-2xl font-bold text-brand mb-6">{SITE_NAME}</div>
      {links.map((link) => (
        <NavLink
          key={link.to}
          to={link.to}
          end={link.to === "/"}
          className={({ isActive }) =>
            "block rounded-lg px-4 py-3 " +
            (isActive ? "bg-line text-ink font-bold" : "text-muted")
          }
        >
          {link.label}
        </NavLink>
      ))}
    </nav>
  );
}