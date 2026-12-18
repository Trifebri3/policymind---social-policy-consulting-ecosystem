import { Wifi, WifiOff } from "lucide-react";
import { Badge } from "@/components/ui/card";

export function ConnectionIndicator({
  state,
}: {
  state: "connected" | "reconnecting" | "disconnected";
}) {
  if (state === "disconnected") {
    return (
      <Badge variant="danger" className="gap-1">
        <WifiOff className="h-3 w-3" />
        Disconnected
      </Badge>
    );
  }
  if (state === "reconnecting") {
    return (
      <Badge variant="warning" className="gap-1">
        <Wifi className="h-3 w-3" />
        Syncing
      </Badge>
    );
  }
  return (
    <Badge variant="success" className="gap-1">
      <Wifi className="h-3 w-3" />
      Connected
    </Badge>
  );
}
