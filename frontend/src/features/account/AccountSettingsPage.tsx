import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { KeyRound, Save } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs } from "@/components/ui/data-table";
import { Select, Switch } from "@/components/ui/select";
import { ChangePasswordDialog } from "@/features/auth/AuthPages";
import { useTranslation } from "@/lib/i18n";
import { governanceService } from "@/services/governance-service";
import { useAuthStore } from "@/stores/auth-store";
import { useUiStore } from "@/stores/ui-store";

export function AccountSettingsPage() {
  const user = useAuthStore((s) => s.user);
  const addToast = useUiStore((s) => s.addToast);
  const setGlobalLanguage = useUiStore((s) => s.setLanguage);
  const { bi } = useTranslation();
  const [tab, setTab] = useState("profile");
  const [pwdOpen, setPwdOpen] = useState(false);

  const prefsQuery = useQuery({
    queryKey: ["account", "preferences"],
    queryFn: () => governanceService.getUserPreferences(),
  });

  const [language, setLanguage] = useState<"id" | "en">(prefsQuery.data?.language || "id");
  const [dateFormat, setDateFormat] = useState<"YYYY-MM-DD" | "DD/MM/YYYY">(
    prefsQuery.data?.date_format || "YYYY-MM-DD"
  );
  const [emailNotif, setEmailNotif] = useState(prefsQuery.data?.email_notifications ?? true);

  async function savePrefs() {
    await governanceService.saveUserPreferences({
      language,
      timezone: "Asia/Jakarta",
      date_format: dateFormat,
      default_landing_page: "/app/overview",
      email_notifications: emailNotif,
    });
    setGlobalLanguage(language);
    addToast({ title: bi("Preferensi pribadi disimpan", "Personal preferences saved"), variant: "success" });
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Akun & Preferensi Pribadi", "Account & Personal Preferences")}</h1>
        <p className="text-sm text-[var(--pm-text-muted)]">
          {bi("Pengaturan akun pribadi yang terpisah dari tata kelola organisasi", "Personal account settings separated from institutional organization governance")}
        </p>
      </div>

      <Tabs
        activeKey={tab}
        onChange={setTab}
        tabs={[
          { key: "profile", label: bi("Profil", "Profile") },
          { key: "preferences", label: bi("Preferensi", "Preferences") },
          { key: "security", label: bi("Keamanan", "Security") },
        ]}
      />

      {tab === "profile" && (
        <Card>
          <CardHeader>
            <CardTitle>{user?.full_name}</CardTitle>
            <CardDescription>{user?.email}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <p><strong>Organization:</strong> {user?.organization.name}</p>
            <div className="flex gap-2 items-center">
              <strong>Current Role(s):</strong>
              {user?.roles.map((r) => (
                <Badge key={r}>{r}</Badge>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {tab === "preferences" && (
        <Card>
          <CardHeader>
            <CardTitle>Display & Localization</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <Select
              label="Language"
              value={language}
              onChange={(e) => setLanguage(e.target.value as "id" | "en")}
              options={[
                { value: "id", label: "Bahasa Indonesia" },
                { value: "en", label: "English" },
              ]}
            />
            <Select
              label="Date Format"
              value={dateFormat}
              onChange={(e) => setDateFormat(e.target.value as "YYYY-MM-DD" | "DD/MM/YYYY")}
              options={[
                { value: "YYYY-MM-DD", label: "YYYY-MM-DD" },
                { value: "DD/MM/YYYY", label: "DD/MM/YYYY" },
              ]}
            />
            <Switch label="Email Notifications" checked={emailNotif} onChange={setEmailNotif} />
            <Button size="sm" onClick={savePrefs}>
              <Save className="h-4 w-4" />
              Save Preferences
            </Button>
          </CardContent>
        </Card>
      )}

      {tab === "security" && (
        <Card>
          <CardHeader>
            <CardTitle>Account Security</CardTitle>
            <CardDescription>Manage your password and session security</CardDescription>
          </CardHeader>
          <CardContent>
            <Button variant="outline" onClick={() => setPwdOpen(true)}>
              <KeyRound className="h-4 w-4" />
              Change Password
            </Button>
          </CardContent>
        </Card>
      )}

      <ChangePasswordDialog open={pwdOpen} onClose={() => setPwdOpen(false)} />
    </div>
  );
}
