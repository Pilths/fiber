import type { CoreStatus } from "@/lib/status";

// Dashboard-only status colours (the --s-* tokens live under .dash in index.css). Status shows as a dot plus the word.
export const DASH_COLOR: Record<CoreStatus, string> = {
  Available: "var(--s-free)",
  Requested: "var(--s-req)",
  Reserved: "var(--s-res)",
  "In use": "var(--s-use)",
};
export const DOT_CLASS = "inline-block h-2.5 w-2.5 flex-none rounded-full";
