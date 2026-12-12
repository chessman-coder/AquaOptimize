import { Menu, Waves } from "lucide-react";
import { useLocation } from "react-router-dom";

interface NavbarProps {
  onMenuClick: () => void;
}

const pageTitles: Record<string, string> = {
  "/": "Dashboard",
  "/data-input": "Data Input",
  "/optimization": "Optimization",
};

export default function Navbar({ onMenuClick }: NavbarProps) {
  const location = useLocation();

  const title = pageTitles[location.pathname] ?? "AquaOptimize";

  return (
    <header className="flex h-20 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-8">
      <div className="flex items-center gap-3">
        <button
          onClick={onMenuClick}
          className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
          aria-label="Open sidebar"
        >
          <Menu size={23} />
        </button>

        <div>
          <h2 className="text-lg font-semibold text-slate-800">{title}</h2>
          <p className="hidden text-xs text-slate-500 sm:block">
            Manage and optimize agricultural water distribution
          </p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <div className="hidden items-center gap-2 rounded-lg bg-cyan-50 px-3 py-2 sm:flex">
          <Waves size={17} className="text-cyan-700" />
          <span className="text-sm font-medium text-cyan-800">
            AquaOptimize
          </span>
        </div>
      </div>
    </header>
  );
}
