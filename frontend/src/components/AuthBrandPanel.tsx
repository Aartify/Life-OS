export function AuthBrandPanel() {
  const hierarchy = [
    { level: "01", label: "Life Area", note: "Career · Health · Craft" },
    { level: "02", label: "Goal", note: "Land SE Internship" },
    { level: "03", label: "Project", note: "Portfolio & DSA System" },
    { level: "04", label: "Milestone", note: "Core API Shipped" },
    { level: "05", label: "Task", note: "Protected time block" },
  ];

  return (
    <aside className="atelier-dark-surface relative hidden lg:flex lg:w-[46%] xl:w-[44%] flex-col justify-between p-12 text-[#f7f4ee] overflow-hidden">
      <div className="reveal reveal-1 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="flex h-8 w-8 items-center justify-center border border-[#f7f4ee]/30 font-display text-lg italic">
            L
          </span>
          <span className="font-display text-2xl tracking-tight">LifeOS</span>
        </div>
        <span className="font-mono text-[11px] uppercase tracking-[0.18em] text-[#c7cfc9]/80">
          v0.1 · Foundation
        </span>
      </div>

      <div className="relative z-10 max-w-md space-y-8 my-auto py-12">
        <div className="reveal reveal-2 space-y-4">
          <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-[#e8a388]">
            Adaptive Personal Operating System
          </p>
          <h1 className="font-display text-5xl xl:text-[56px] leading-[1.03] tracking-tight text-[#fffdf9]">
            Your life changes.
            <br />
            <span className="italic text-[#dce8e3]">Your system adapts.</span>
          </h1>
          <p className="text-[15px] leading-relaxed text-[#cfd8d3]">
            One connected desk for your goals, projects, habits, and calendar.
            When a deadline shifts or you need rest, LifeOS recalculates the
            consequences—and waits for your approval.
          </p>
        </div>

        <div className="reveal reveal-3 border-t border-[#f7f4ee]/15 pt-6 space-y-3">
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-[#b9c6bf]">
            Life Context Graph
          </p>
          <div className="space-y-2">
            {hierarchy.map((item, idx) => (
              <div
                key={item.level}
                className="flex items-center gap-3 text-sm"
                style={{ paddingLeft: `${idx * 14}px` }}
              >
                <span className="font-mono text-[11px] text-[#e8a388]">
                  {item.level}
                </span>
                <span className="font-medium text-[#fffdf9]">{item.label}</span>
                <span className="h-px flex-1 bg-[#f7f4ee]/12" />
                <span className="text-xs text-[#b9c6bf]">{item.note}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="reveal reveal-4 flex items-center justify-between border-t border-[#f7f4ee]/12 pt-5 text-xs text-[#b9c6bf]">
        <span>Human approval before schedule changes</span>
        <span className="font-mono text-[11px]">PostgreSQL · Local-first</span>
      </div>
    </aside>
  );
}
