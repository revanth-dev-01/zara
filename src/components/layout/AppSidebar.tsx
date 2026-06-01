import { NavLink } from "react-router";
import { Home, ListTodo, Brain, Settings, Sparkles } from "lucide-react";

const NAV = [
  { to: "/",         icon: Home,     label: "Dashboard" },
  { to: "/tasks",    icon: ListTodo, label: "Tasks"     },
  { to: "/memory",   icon: Brain,    label: "Memory"    },
  { to: "/settings", icon: Settings, label: "Settings"  },
];

export function AppSidebar() {
  return (
    <aside
      className="w-52 flex flex-col py-5 shrink-0"
      style={{
        background: "oklch(0.13 0.02 268 / 0.85)",
        borderRight: "1px solid oklch(0.28 0.025 268 / 0.5)",
        backdropFilter: "blur(20px)",
      }}
    >
      {/* Logo */}
      <div className="flex items-center gap-3 px-4 mb-7">
        <div
          className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0"
          style={{
            background: "linear-gradient(135deg, oklch(0.64 0.24 292), oklch(0.55 0.22 310))",
            boxShadow: "0 0 18px oklch(0.64 0.24 292 / 0.45)",
          }}
        >
          <Sparkles size={15} className="text-white" />
        </div>
        <span
          className="text-white font-semibold text-[15px]"
          style={{ fontFamily: "Space Grotesk, sans-serif", letterSpacing: "0.04em" }}
        >
          ZARA
        </span>
      </div>

      {/* Navigation */}
      <nav className="flex flex-col gap-0.5 px-2 flex-1">
        {NAV.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl text-sm transition-all duration-150 ${
                isActive
                  ? "text-white font-medium"
                  : "text-white/35 hover:text-white/65 hover:bg-white/[0.04]"
              }`
            }
            style={({ isActive }) =>
              isActive
                ? {
                    background: "linear-gradient(90deg, oklch(0.64 0.24 292 / 0.16), oklch(0.64 0.24 292 / 0.04))",
                    borderLeft: "2px solid oklch(0.64 0.24 292 / 0.8)",
                    padding: "10px 12px 10px 10px",
                  }
                : { padding: "10px 12px" }
            }
          >
            {({ isActive }) => (
              <>
                <Icon size={16} style={isActive ? { color: "oklch(0.76 0.20 292)" } : {}} />
                <span style={{ fontFamily: "Space Grotesk, sans-serif" }}>{label}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Footer version tag */}
      <div className="px-4 pb-1">
        <div
          className="text-[11px] text-center py-1.5 rounded-lg"
          style={{
            color: "oklch(0.38 0.03 268)",
            background: "oklch(0.155 0.015 268)",
            fontFamily: "Space Grotesk, sans-serif",
            letterSpacing: "0.1em",
          }}
        >
          v 0.1.0
        </div>
      </div>
    </aside>
  );
}
