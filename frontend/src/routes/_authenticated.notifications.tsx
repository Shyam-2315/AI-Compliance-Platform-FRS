import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button, Card, EmptyState, ErrorBox, PageHeader, Spinner } from "@/components/ui-bits";

type Notification = {
  id: number;
  title: string;
  message: string;
  type: string;
  is_read: boolean;
  created_at: string;
};

export const Route = createFileRoute("/_authenticated/notifications")({
  component: NotificationsPage,
});

function NotificationsPage() {
  const [items, setItems] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  function load() {
    setLoading(true);
    setError(null);
    api.get<Notification[]>("/notifications", { params: { limit: 100 } })
      .then((response) => setItems(response.data))
      .catch((err) => setError(getApiErrorMessage(err, "Failed to load notifications")))
      .finally(() => setLoading(false));
  }

  useEffect(load, []);

  async function markRead(notificationId: number) {
    try {
      await api.patch(`/notifications/${notificationId}/read`);
      setItems((current) =>
        current.map((item) => (item.id === notificationId ? { ...item, is_read: true } : item)),
      );
      toast.success("Notification marked as read.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Failed to update notification"));
    }
  }

  async function markAllRead() {
    try {
      await api.post("/notifications/mark-all-read");
      setItems((current) => current.map((item) => ({ ...item, is_read: true })));
      toast.success("All notifications marked as read.");
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Failed to update notifications"));
    }
  }

  return (
    <div>
      <PageHeader
        title="Notifications"
        description="Platform activity updates, report exports, and workflow alerts."
        action={<Button variant="secondary" onClick={markAllRead}>Mark All Read</Button>}
      />
      <Card className="overflow-hidden">
        {loading ? <Spinner /> : error ? <div className="p-4"><ErrorBox error={error} onRetry={load} /></div> : items.length === 0 ? (
          <EmptyState title="No notifications" description="You are caught up." />
        ) : (
          <div className="divide-y divide-slate-100">
            {items.map((item) => (
              <div
                key={item.id}
                className={`flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-start sm:justify-between ${item.is_read ? "bg-white" : "bg-blue-50/40"}`}
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <div className="text-sm font-semibold text-slate-900">{item.title}</div>
                    {!item.is_read && <span className="h-2 w-2 rounded-full bg-blue-600" />}
                  </div>
                  <div className="mt-1 text-sm leading-6 text-slate-600">{item.message}</div>
                  <div className="mt-2 text-xs uppercase tracking-[0.16em] text-slate-400">
                    {item.type} | {new Date(item.created_at).toLocaleString()}
                  </div>
                </div>
                <div className="shrink-0">
                  <Button
                    variant="secondary"
                    onClick={() => markRead(item.id)}
                    disabled={item.is_read}
                  >
                    {item.is_read ? "Read" : "Mark Read"}
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
