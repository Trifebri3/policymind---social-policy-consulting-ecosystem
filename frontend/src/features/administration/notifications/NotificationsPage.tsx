import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CheckCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/select";
import { useTranslation } from "@/lib/i18n";
import { governanceService } from "@/services/governance-service";
import type { NotificationCategory } from "@/types/governance";

export function NotificationsPage() {
  const queryClient = useQueryClient();
  const { bi } = useTranslation();
  const [catFilter, setCatFilter] = useState<NotificationCategory | "all">("all");

  const query = useQuery({
    queryKey: ["notifications"],
    queryFn: ({ signal }) => governanceService.listNotifications(signal),
    refetchInterval: 30_000,
  });

  const markReadMut = useMutation({
    mutationFn: (id: string) => governanceService.markNotificationRead(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["notifications"] }),
  });

  const items = (query.data?.items || []).filter((n) => catFilter === "all" || n.category === catFilter);
  const unreadCount = (query.data?.items || []).filter((n) => !n.read).length;

  async function markAllRead() {
    for (const n of items.filter((i) => !i.read)) {
      await governanceService.markNotificationRead(n.notification_id);
    }
    queryClient.invalidateQueries({ queryKey: ["notifications"] });
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-2.5">
          <Bell className="h-5 w-5 text-[var(--pm-primary)]" />
          <div>
            <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Pusat Notifikasi", "Notification Center")}</h1>
            <p className="text-sm text-[var(--pm-text-muted)]">{unreadCount} {bi("notifikasi belum dibaca", "unread notifications")}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Select
            aria-label="Filter notifications by category"
            value={catFilter}
            onChange={(e) => setCatFilter(e.target.value as NotificationCategory | "all")}
            options={[
              { value: "all", label: "All Categories" },
              { value: "project", label: "Project" },
              { value: "document", label: "Document" },
              { value: "extraction", label: "Extraction" },
              { value: "review", label: "Review" },
              { value: "analysis", label: "Analysis" },
              { value: "report", label: "Report" },
              { value: "governance", label: "Governance" },
              { value: "invitation", label: "Invitation" },
            ]}
          />
          <Button size="sm" variant="outline" onClick={markAllRead} disabled={unreadCount === 0}>
            <CheckCheck className="h-4 w-4" />
            Mark All Read
          </Button>
        </div>
      </div>

      {query.isLoading ? (
        <LoadingState message="Loading notifications..." />
      ) : query.isError ? (
        <ErrorState description="Failed to load notifications." />
      ) : items.length === 0 ? (
        <EmptyState title="No notifications" description="You are all caught up." />
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <Card key={n.notification_id} className={n.read ? "opacity-75" : "border-[var(--pm-primary)]"}>
              <CardHeader className="flex flex-row items-start justify-between gap-2 pb-2">
                <div>
                  <CardTitle className="text-sm">{n.title}</CardTitle>
                  <CardDescription>{n.category.toUpperCase()} • {n.created_at}</CardDescription>
                </div>
                <Badge variant={n.read ? "default" : "accent"}>{n.read ? "Read" : "Unread"}</Badge>
              </CardHeader>
              <CardContent className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-sm">
                <p>{n.message}</p>
                <div className="flex gap-2">
                  {n.target_route && (
                    <Link to={n.target_route}>
                      <Button size="sm" variant="outline">Open</Button>
                    </Link>
                  )}
                  {!n.read && (
                    <Button size="sm" variant="secondary" onClick={() => markReadMut.mutate(n.notification_id)}>
                      Mark Read
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
