import { EmptyState } from "@/components/feedback/states";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export function PlaceholderPage({
  title,
  sprint,
  description,
}: {
  title: string;
  sprint: string;
  description: string;
}) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-[var(--pm-text)]">{title}</h1>
          <p className="text-sm text-[var(--pm-text-muted)]">{description}</p>
        </div>
        <Badge variant="accent">Planned: {sprint}</Badge>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Module Foundation Ready</CardTitle>
          <CardDescription>Protected route and permission shell verified in Sprint 9A.</CardDescription>
        </CardHeader>
        <CardContent>
          <EmptyState
            title={`${title} is scheduled for ${sprint}`}
            description="Navigation, layout, and role-based access control are active. Full domain functionality will be delivered in the designated sprint."
          />
        </CardContent>
      </Card>
    </div>
  );
}
