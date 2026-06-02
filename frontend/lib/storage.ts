/**
 * Local bookmarks for configurations. The API has no "list configs" endpoint
 * (out of scope), so the UI remembers the ones you create/open here.
 */
export interface SavedConfig {
  id: number;
  orgId: number;
  createdAt: string;
}

const TOKEN_KEY = "bk_token";
const CONFIGS_KEY = "bk_configs";

export const tokenStore = {
  get: () => (typeof window === "undefined" ? "" : localStorage.getItem(TOKEN_KEY) ?? ""),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
};

export function loadConfigs(): SavedConfig[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(localStorage.getItem(CONFIGS_KEY) ?? "[]");
  } catch {
    return [];
  }
}

export function saveConfig(entry: SavedConfig): SavedConfig[] {
  const next = [entry, ...loadConfigs().filter((c) => c.id !== entry.id)];
  localStorage.setItem(CONFIGS_KEY, JSON.stringify(next));
  return next;
}

export function removeConfig(id: number): SavedConfig[] {
  const next = loadConfigs().filter((c) => c.id !== id);
  localStorage.setItem(CONFIGS_KEY, JSON.stringify(next));
  return next;
}
