export interface NavItem {
  path: string;
  label: string;
}

// Single source of truth for sidebar links and routes.
export const NAV_ITEMS: NavItem[] = [
  { path: "/campaigns", label: "Campaigns" },
  { path: "/runs", label: "Runs" },
  { path: "/review", label: "Review" },
  { path: "/leads", label: "Leads" },
  { path: "/settings", label: "Settings" },
];
