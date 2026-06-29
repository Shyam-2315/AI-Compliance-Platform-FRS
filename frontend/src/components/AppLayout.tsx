import { Link, Outlet, useNavigate, useRouterState } from "@tanstack/react-router";
import { LayoutDashboard, Users, UserRound, FileText, BarChart3, LogOut, Shield, Menu, X, Settings, Building2, ScrollText, Database, Bell } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { api, clearToken } from "@/lib/api";

const orgAdminNav = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/users-access", label: "Team Management", icon: Users },
  { to: "/providers", label: "Provider Management", icon: Users },
  { to: "/patients", label: "Patients", icon: UserRound },
  { to: "/claims", label: "Claims", icon: FileText },
  { to: "/reports", label: "Reports & Analytics", icon: BarChart3 },
  { to: "/audit-logs", label: "Audit Logs", icon: ScrollText },
  { to: "/notifications", label: "Notifications", icon: Bell },
  { to: "/settings/change-password", label: "Settings", icon: Settings },
] as const;

const superAdminNav = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/organizations", label: "Organizations", icon: Building2 },
  { to: "/users-access", label: "Users & Access", icon: Users },
  { to: "/masters", label: "Masters", icon: Database },
  { to: "/reports", label: "Reports", icon: BarChart3 },
  { to: "/audit-logs", label: "Audit Logs", icon: ScrollText },
  { to: "/notifications", label: "Notifications", icon: Bell },
  { to: "/settings/change-password", label: "Settings", icon: Settings },
] as const;

const claimAnalystNav = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/claims", label: "Claim Analyst", icon: FileText },
  { to: "/providers", label: "Providers", icon: Users },
  { to: "/patients", label: "Patients", icon: UserRound },
  { to: "/reports", label: "Reports", icon: BarChart3 },
  { to: "/notifications", label: "Notifications", icon: Bell },
  { to: "/settings/change-password", label: "Settings", icon: Settings },
] as const;

type Me = { role?: string; email?: string };
type Notification = {
  id: number;
  title: string;
  message: string;
  type: string;
  is_read: boolean;
  created_at: string;
};

export function AppLayout() {
  const navigate = useNavigate();
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  const [open, setOpen] = useState(false);
  const [me, setMe] = useState<Me | null>(null);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [notifications, setNotifications] = useState<Notification[]>([]);

  useEffect(() => {
    api.get<Me>("/auth/me").then((res) => setMe(res.data)).catch(() => setMe(null));
    loadNotifications();
  }, []);

  const nav = useMemo(() => {
    if (me?.role === "SUPER_ADMIN") return superAdminNav;
    if (me?.role === "CLAIM_ANALYST") return claimAnalystNav;
    return orgAdminNav;
  }, [me?.role]);

  function logout() {
    clearToken();
    navigate({ to: "/login" });
  }

  function loadNotifications() {
    api.get<Notification[]>("/notifications", { params: { limit: 10 } })
      .then((res) => setNotifications(res.data))
      .catch(() => setNotifications([]));
  }

  async function markRead(notification: Notification) {
    try {
      await api.patch(`/notifications/${notification.id}/read`);
      loadNotifications();
    } catch {
      toast.error("Failed to mark notification as read.");
    }
  }

  async function markAllRead() {
    try {
      await api.post("/notifications/mark-all-read");
      loadNotifications();
      toast.success("Notifications updated.");
    } catch {
      toast.error("Failed to update notifications.");
    }
  }

  const unreadCount = notifications.filter((notification) => !notification.is_read).length;

  return (
    <div className="min-h-screen bg-slate-50 flex">
      {/* Sidebar */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-40 w-64 bg-white border-r border-slate-200 transform transition-transform ${
          open ? "translate-x-0" : "-translate-x-full"
        } lg:translate-x-0 flex flex-col`}
      >
        <div className="h-16 px-5 flex items-center gap-2 border-b border-slate-200">
          <div className="h-9 w-9 rounded-lg bg-gradient-to-br from-blue-600 to-teal-500 flex items-center justify-center">
            <Shield className="h-5 w-5 text-white" />
          </div>
          <div className="leading-tight">
            <div className="text-sm font-semibold text-slate-900">AI Compliance</div>
            <div className="text-[11px] text-slate-500">Healthcare Platform</div>
          </div>
        </div>
        <nav className="flex-1 p-3 space-y-1">
          {nav.map((item) => {
            const active = pathname === item.to || pathname.startsWith(item.to + "/");
            const Icon = item.icon;
            return (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setOpen(false)}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition ${
                  active
                    ? "bg-blue-50 text-blue-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="p-3 border-t border-slate-200">
          <button
            onClick={logout}
            className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium text-slate-600 hover:bg-red-50 hover:text-red-700 transition"
          >
            <LogOut className="h-4 w-4" />
            Logout
          </button>
        </div>
      </aside>

      {open && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/40 lg:hidden"
          onClick={() => setOpen(false)}
        />
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-white border-b border-slate-200 px-4 lg:px-8 flex items-center justify-between sticky top-0 z-20">
          <div className="flex items-center gap-3">
            <button
              className="lg:hidden p-2 rounded-md hover:bg-slate-100"
              onClick={() => setOpen((v) => !v)}
            >
              {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <h1 className="text-base font-semibold text-slate-900">AI Compliance Platform</h1>
          </div>
          <div className="flex items-center gap-3">
            <div className="relative">
              <button
                onClick={() => setNotificationsOpen((value) => !value)}
                className="relative h-9 w-9 rounded-full border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 flex items-center justify-center"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute -top-1 -right-1 min-w-5 h-5 px-1 rounded-full bg-red-600 text-white text-[11px] flex items-center justify-center">
                    {unreadCount}
                  </span>
                )}
              </button>
              {notificationsOpen && (
                <div className="absolute right-0 mt-2 w-80 max-w-[calc(100vw-2rem)] bg-white border border-slate-200 rounded-lg shadow-lg z-50 overflow-hidden">
                  <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between">
                    <div className="text-sm font-semibold text-slate-900">Notifications</div>
                    <button onClick={markAllRead} className="text-xs text-blue-600 hover:underline">Mark all read</button>
                  </div>
                  {notifications.length === 0 ? (
                    <div className="px-4 py-8 text-center text-sm text-slate-500">No notifications</div>
                  ) : (
                    <div className="max-h-96 overflow-y-auto divide-y divide-slate-100">
                      {notifications.map((notification) => (
                        <button
                          key={notification.id}
                          onClick={() => markRead(notification)}
                          className={`w-full text-left px-4 py-3 hover:bg-slate-50 ${notification.is_read ? "bg-white" : "bg-blue-50/50"}`}
                        >
                          <div className="flex items-start justify-between gap-3">
                            <div className="min-w-0">
                              <div className="text-sm font-medium text-slate-900 truncate">{notification.title}</div>
                              <div className="text-xs text-slate-600 mt-1 line-clamp-2">{notification.message}</div>
                            </div>
                            {!notification.is_read && <span className="h-2 w-2 rounded-full bg-blue-600 mt-1.5 shrink-0" />}
                          </div>
                          <div className="text-[11px] text-slate-400 mt-2">{new Date(notification.created_at).toLocaleString()}</div>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
            <span className="hidden sm:inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full bg-teal-50 text-teal-700 border border-teal-200">
              <span className="h-1.5 w-1.5 rounded-full bg-teal-500" />
              Live
            </span>
            {me?.role && (
              <span className="hidden md:inline-flex items-center rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-600">
                {me.role.replaceAll("_", " ")}
              </span>
            )}
            <div className="h-9 w-9 rounded-full bg-gradient-to-br from-slate-700 to-slate-900 text-white text-sm font-medium flex items-center justify-center">
              {me?.email?.slice(0, 1).toUpperCase() || "A"}
            </div>
          </div>
        </header>
        <main className="flex-1 p-4 lg:p-8 overflow-x-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
