// UI state: which tab and check are open, and the list filters. Server data lives in TanStack Query.
import { create } from "zustand";
import type { Verdict } from "./api";

export type VerdictFilter = "all" | Verdict;
export type Tab = "activity" | "connect";

interface UiState {
  tab: Tab;
  selectedId: string | null;
  verdictFilter: VerdictFilter;
  flaggedOnly: boolean;
  setTab: (tab: Tab) => void;
  select: (id: string | null) => void;
  setVerdictFilter: (filter: VerdictFilter) => void;
  toggleFlaggedOnly: () => void;
}

// The URL can open a tab or a check directly: #connect opens the connect guide, #check=<id> opens that check.
const tabFromUrl = (): Tab => (window.location.hash === "#connect" ? "connect" : "activity");
const checkFromUrl = (): string | null => window.location.hash.match(/^#check=([\w-]+)$/)?.[1] ?? null;

export const useLogStore = create<UiState>((set) => ({
  tab: tabFromUrl(),
  selectedId: checkFromUrl(),
  verdictFilter: "all",
  flaggedOnly: false,
  setTab: (tab) => {
    history.replaceState(null, "", tab === "connect" ? "#connect" : window.location.pathname);
    set({ tab });
  },
  select: (id) => set({ selectedId: id }),
  setVerdictFilter: (verdictFilter) => set({ verdictFilter }),
  toggleFlaggedOnly: () => set((s) => ({ flaggedOnly: !s.flaggedOnly })),
}));
