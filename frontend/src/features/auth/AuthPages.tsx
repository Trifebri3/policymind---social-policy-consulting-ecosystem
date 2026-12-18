import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { z } from "zod";
import { LoadingState, ToastContainer } from "@/components/feedback/states";
import { Button } from "@/components/ui/button";
import { BrandLogo } from "@/components/ui/BrandLogo";
import { LanguageSwitcher } from "@/components/ui/LanguageSwitcher";
import { Alert, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { useTranslation } from "@/lib/i18n";
import { canAccessRoute } from "@/lib/permissions";
import type { NormalizedApiError } from "@/lib/api-client";
import { authAdapter } from "@/services/auth-adapter";
import { useAuthStore } from "@/stores/auth-store";
import { useUiStore } from "@/stores/ui-store";
import type { UserRole } from "@/types/auth";

const loginSchema = z.object({
  email: z.string().email("Enter a valid institutional email address."),
  password: z.string().min(6, "Password must be at least 6 characters."),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { setUser, sessionExpired } = useAuthStore();
  const addToast = useUiStore((s) => s.addToast);
  const { t, language } = useTranslation();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

  const from = (location.state as { from?: { pathname: string } } | null)?.from?.pathname || "/app/overview";

  async function onSubmit(values: LoginFormValues) {
    setServerError(null);
    try {
      const user = await authAdapter.login(values);
      setUser(user);
      addToast({
        title: t("auth.loginSuccessTitle"),
        description:
          user.auth_source === "dev_adapter"
            ? language === "id"
              ? `Masuk sebagai ${user.roles.join(", ")} (Mode Development).`
              : `Signed in as ${user.roles.join(", ")} (Development Auth Adapter).`
            : `${user.full_name}`,
        variant: "success",
      });
      navigate(from, { replace: true });
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      const msg =
        apiErr.message ||
        (language === "id"
          ? "Email atau password tidak sesuai. Pastikan password minimal 6 karakter."
          : "Authentication failed. Password must be at least 6 characters.");
      setServerError(msg);
      addToast({
        title: t("auth.loginFailedTitle"),
        description: msg,
        variant: "error",
      });
    }
  }

  return (
    <div className="relative min-h-screen flex items-center justify-center overflow-hidden bg-gradient-to-br from-white via-[#f8fdfc] to-[#ecfaf8] p-4">
      <div className="absolute top-4 right-4 z-10">
        <LanguageSwitcher />
      </div>
      <div aria-hidden="true" className="pointer-events-none absolute -top-24 -right-24 h-96 w-96 rounded-full bg-teal-100/45 blur-3xl" />
      <div aria-hidden="true" className="pointer-events-none absolute -bottom-24 -left-24 h-96 w-96 rounded-full bg-emerald-100/40 blur-3xl" />

      <div className="pm-animate-fade-up relative w-full max-w-md space-y-6">
        <div className="flex flex-col items-center text-center">
          <BrandLogo variant="hero" className="mb-2" />
        </div>

        <Card>
          <CardHeader>
            <CardTitle>{t("auth.title")}</CardTitle>
            <CardDescription>{t("auth.subtitle")}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {sessionExpired && (
              <Alert variant="warning" title="Session Expired">
                Your session has expired. Please sign in again to continue.
              </Alert>
            )}
            {serverError && <Alert variant="danger">{serverError}</Alert>}

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              <Input
                label={t("auth.emailLabel")}
                type="email"
                placeholder="analyst@institution.go.id"
                error={errors.email?.message}
                {...register("email")}
              />
              <Input
                label={t("auth.passwordLabel")}
                type="password"
                placeholder="••••••••"
                error={errors.password?.message}
                {...register("password")}
              />
              <div className="flex items-center justify-between text-xs">
                <Link to="/forgot-password" className="text-[var(--pm-primary)] hover:underline">
                  {t("auth.forgotPassword")}
                </Link>
                <Link to="/register" className="text-[var(--pm-text-muted)] hover:underline">
                  {t("auth.requestAccess")}
                </Link>
              </div>
              <Button type="submit" className="w-full" loading={isSubmitting}>
                {t("auth.signIn")}
              </Button>
            </form>

            <div className="rounded-[var(--pm-radius-md)] border border-teal-200/80 bg-[#f2fbf9] p-3.5 text-xs text-[#0f2928] space-y-1.5">
              <p className="font-semibold text-[#0f766e]">{t("auth.guideTitle")}</p>
              <p className="text-[#5b7876] leading-relaxed">{t("auth.guideBody")}</p>
              <div className="pt-1 border-t border-teal-200/60 text-[11px] space-y-0.5 text-[#0f2928]">
                <p>• <strong>{t("auth.guideAdmin")}</strong> <code className="font-mono text-[#0f766e]">admin@policymind.id</code> {t("auth.guidePassNote")}</p>
                <p>• <strong>{t("auth.guideAnalyst")}</strong> <code className="font-mono text-[#0f766e]">analyst@policymind.id</code> {t("auth.guidePassNote")}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
      <ToastContainer />
    </div>
  );
}

export function RegisterPage() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--pm-bg)] p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>Institutional Registration</CardTitle>
          <CardDescription>Account provisioning policy</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <Alert variant="info" title="Organization-Managed Access">
            Self-registration is disabled until backend <code>/api/v1/auth/register</code> is enabled. Contact your
            Organization Admin to provision your institutional account.
          </Alert>
          <Link to="/login" className="block">
            <Button variant="outline" className="w-full">
              Back to Sign In
            </Button>
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [submitted, setSubmitted] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!email) return;
    await authAdapter.requestPasswordReset(email);
    setSubmitted(true);
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--pm-bg)] p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>Forgot Password</CardTitle>
          <CardDescription>Request a password reset link</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {submitted ? (
            <Alert variant="success">
              If an account exists for <strong>{email}</strong>, password reset instructions have been queued.
            </Alert>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <Input
                label="Institutional Email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <Button type="submit" className="w-full">
                Send Reset Instructions
              </Button>
            </form>
          )}
          <Link to="/login" className="block text-center text-xs text-[var(--pm-primary)] hover:underline">
            Return to Sign In
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}

export function ResetPasswordPage() {
  const [password, setPassword] = useState("");
  const [done, setDone] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (password.length < 6) return;
    await authAdapter.resetPassword("token", password);
    setDone(true);
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--pm-bg)] p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>Reset Password</CardTitle>
          <CardDescription>Set a new password for your POLICYMIND account</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {done ? (
            <Alert variant="success">Password updated. You may now sign in.</Alert>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <Input
                label="New Password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                minLength={6}
                required
              />
              <Button type="submit" className="w-full">
                Update Password
              </Button>
            </form>
          )}
          <Link to="/login" className="block text-center text-xs text-[var(--pm-primary)] hover:underline">
            Return to Sign In
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}

export function ChangePasswordDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const addToast = useUiStore((s) => s.addToast);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    await authAdapter.changePassword({
      current_password: currentPassword,
      new_password: newPassword,
    });
    addToast({ title: "Password change submitted", variant: "success" });
    setCurrentPassword("");
    setNewPassword("");
    onClose();
  }

  return (
    <Dialog open={open} onClose={onClose} title="Change Password" description="Update your account credentials.">
      <form onSubmit={handleSubmit} className="space-y-4">
        <Input
          label="Current Password"
          type="password"
          value={currentPassword}
          onChange={(e) => setCurrentPassword(e.target.value)}
          required
        />
        <Input
          label="New Password"
          type="password"
          value={newPassword}
          onChange={(e) => setNewPassword(e.target.value)}
          minLength={6}
          required
        />
        <div className="flex justify-end gap-2">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit">Save Password</Button>
        </div>
      </form>
    </Dialog>
  );
}

export function UnauthorizedPage() {
  return (
    <div className="flex min-h-[60vh] items-center justify-center p-6">
      <Card className="max-w-md w-full">
        <CardHeader>
          <CardTitle>Access Restricted</CardTitle>
          <CardDescription>403 — Insufficient Permissions</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-sm text-[var(--pm-text-muted)]">
            Your current institutional role does not include permission to access this workspace section.
          </p>
          <Link to="/app/overview">
            <Button variant="primary">Return to Overview</Button>
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}

export function NotFoundPage() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--pm-bg)] p-6">
      <Card className="max-w-md w-full">
        <CardHeader>
          <CardTitle>Page Not Found</CardTitle>
          <CardDescription>404 — Route does not exist</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-sm text-[var(--pm-text-muted)]">
            The requested POLICYMIND route could not be found.
          </p>
          <Link to="/app/overview">
            <Button variant="primary">Go to Workspace</Button>
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}

export function ProtectedRoute({
  children,
  requiredPermissions,
  requiredRoles,
}: {
  children: React.ReactNode;
  requiredPermissions?: string[];
  requiredRoles?: UserRole[];
}) {
  const { user, isRestoring } = useAuthStore();
  const location = useLocation();

  if (isRestoring) {
    return <LoadingState message="Restoring institutional session..." />;
  }
  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }
  if (!canAccessRoute(user, requiredPermissions, requiredRoles)) {
    return <UnauthorizedPage />;
  }
  return <>{children}</>;
}
