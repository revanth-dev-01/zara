import { useState } from "react";
import { useMemorySearch } from "@/lib/api";
import { Search } from "lucide-react";
import { useDebounce } from "@/lib/useDebounce";

export function MemoryBrowser() {
  const [query, setQuery] = useState("");
  const debouncedQ = useDebounce(query, 300);
  const { data: results = [], isFetching } = useMemorySearch(debouncedQ);

  return (
    <div className="flex flex-col gap-4">
      <div className="relative">
        <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30" />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search your conversation history…"
          className="w-full pl-9 pr-4 py-2.5 rounded-xl border border-white/10 text-sm text-white placeholder-white/20 outline-none focus:border-white/20"
          style={{ background: "oklch(0.23 0.006 100 / 0.7)" }}
        />
      </div>

      {debouncedQ && (
        <div className="flex flex-col gap-2">
          {isFetching && <div className="text-xs text-white/30">Searching…</div>}
          {!isFetching && results.length === 0 && (
            <div className="text-sm text-white/20">No results for "{debouncedQ}"</div>
          )}
          {results.map((r, i) => (
            <div key={i}
                 className="rounded-xl p-3 border border-white/5"
                 style={{ background: "oklch(0.23 0.006 100 / 0.5)" }}>
              <p className="text-sm text-white/70 line-clamp-2">{r.content}</p>
              <p className="text-xs text-white/30 mt-1">
                {new Date(r.created_at).toLocaleString()}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
