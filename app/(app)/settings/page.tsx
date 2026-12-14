"use client";

import { useEffect, useState } from "react";
import { useTheme } from "next-themes";
import { toast } from "sonner";
import { Loader2, Monitor, Moon, Sun, LogOut } from "lucide-react";
import { PageHeader } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/lib/auth-context";

export default function SettingsPage() {
  const { user, updateProfile, logout } = useAuth();
  const { theme, setTheme, resolvedTheme } = useTheme();

  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [institution, setInstitution] = useState(user?.institution ?? "");
  const [password, setPassword] = useState("");
  const [currentPassword, setCurrentPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);
  const [mounted, setMounted] = useState(false);

  useEffect(() => setMounted(true), []);

  useEffect(() => {
    setFullName(user?.full_name ?? "");
    setInstitution(user?.institution ?? "");
  }, [user]);

  async function handleSave(event: React.FormEvent) {
    event.preventDefault();
    const errors: Record<string, string> = {};
    if (!fullName.trim()) errors.full_name = "Enter your name.";
    if (password) {
      if (password.length < 8) errors.password = "Use at least 8 characters.";
      if (!currentPassword)
        errors.current_password = "Enter your current password to confirm the change.";
    }
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) return;

    setSaving(true);
    try {
      await updateProfile({
        full_name: fullName.trim(),
        institution: institution.trim(),
        ...(password
          ? { password, current_password: currentPassword }
          : {}),
      });
      setPassword("");
      setCurrentPassword("");
      toast.success("Profile updated");
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "The profile could not be saved.",
      );
    } finally {
      setSaving(false);
    }
  }

  const themes = [
    { value: "light", label: "Light", Icon: Sun },
    { value: "dark", label: "Dark", Icon: Moon },
    { value: "system", label: "System", Icon: Monitor },
  ];

  return (
    <div className="space-y-8">
      <PageHeader
        title="Settings"
        description="Your account details and how OpenCheckAI looks on this device."
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-6">
          <h2 className="text-base font-semibold text-foreground">Profile</h2>
          <p className="mt-1 text-sm text-muted-foreground">{user?.email}</p>

          <form onSubmit={handleSave} className="mt-5 space-y-4" noValidate>
            <div className="space-y-1.5">
              <Label htmlFor="full_name">Full name</Label>
              <Input
                id="full_name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                autoComplete="name"
                aria-invalid={Boolean(fieldErrors.full_name)}
                className="h-11"
              />
              {fieldErrors.full_name && (
                <p className="text-xs text-destructive">{fieldErrors.full_name}</p>
              )}
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="institution">Institution</Label>
              <Input
                id="institution"
                value={institution}
                onChange={(e) => setInstitution(e.target.value)}
                autoComplete="organization"
                placeholder="University of Edinburgh"
                className="h-11"
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="current_password">Current password</Label>
              <Input
                id="current_password"
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                autoComplete="current-password"
                placeholder="Required to change your password"
                aria-invalid={Boolean(fieldErrors.current_password)}
                className="h-11"
              />
              {fieldErrors.current_password && (
                <p className="text-xs text-destructive">
                  {fieldErrors.current_password}
                </p>
              )}
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="new_password">New password</Label>
              <Input
                id="new_password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="new-password"
                placeholder="Leave blank to keep the current password"
                aria-invalid={Boolean(fieldErrors.password)}
                className="h-11"
              />
              {fieldErrors.password && (
                <p className="text-xs text-destructive">{fieldErrors.password}</p>
              )}
              <p className="text-xs text-muted-foreground">
                Changing your password signs out every other session.
              </p>
            </div>

            <Button type="submit" disabled={saving}>
              {saving ? (
                <>
                  <Loader2 className="animate-spin" />
                  Saving…
                </>
              ) : (
                "Save changes"
              )}
            </Button>
          </form>
        </Card>

        <div className="space-y-6">
          <Card className="p-6">
            <h2 className="text-base font-semibold text-foreground">Appearance</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Choose how OpenCheckAI looks on this device.
            </p>
            <div
              className="mt-4 grid grid-cols-3 gap-2"
              role="group"
              aria-label="Theme"
            >
              {themes.map((option) => {
                const active = mounted && theme === option.value;
                return (
                  <button
                    key={option.value}
                    type="button"
                    onClick={() => setTheme(option.value)}
                    aria-pressed={active}
                    className={`flex flex-col items-center gap-1.5 rounded-xl border px-3 py-4 text-sm font-medium transition-colors ${
                      active
                        ? "border-primary bg-primary/10 text-primary"
                        : "border-border text-muted-foreground hover:bg-muted"
                    }`}
                  >
                    <option.Icon className="h-5 w-5" />
                    {option.label}
                  </button>
                );
              })}
            </div>
            {mounted && resolvedTheme && (
              <p className="mt-3 text-xs text-muted-foreground">
                Currently rendering the {resolvedTheme} theme.
              </p>
            )}
          </Card>

          <Card className="p-6">
            <h2 className="text-base font-semibold text-foreground">Session</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Sign out of OpenCheckAI on this device.
            </p>
            <Button variant="outline" className="mt-4" onClick={logout}>
              <LogOut />
              Sign out
            </Button>
          </Card>
        </div>
      </div>
    </div>
  );
}
