import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { Play } from "lucide-react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Alert, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Checkbox } from "@/components/ui/select";
import type { NormalizedApiError } from "@/lib/api-client";
import { useTranslation } from "@/lib/i18n";
import { intelligenceService } from "@/services/intelligence-service";
import { useAuthStore } from "@/stores/auth-store";
import { useUiStore } from "@/stores/ui-store";

const problemSchema = z.object({
  problem_statement: z.string().min(10, "Define the main problem statement (at least 10 characters)."),
  country: z.string().min(2, "Country is required."),
  regency: z.string().min(2, "Specify a clear geographic scope (regency/province)."),
  domains: z.string().min(2, "Specify at least one development domain."),
  affected_population: z.string().min(2, "Specify affected population."),
  time_period: z.string().min(2, "Specify study time period."),
  objectives: z.string().min(5, "Specify analysis objectives."),
  budget: z.string().optional(),
  document_text: z.string().optional(),
  require_human_approval: z.boolean(),
});

type ProblemFormValues = z.infer<typeof problemSchema>;

export function AnalysisCreatePage() {
  const user = useAuthStore((s) => s.user);
  const addToast = useUiStore((s) => s.addToast);
  const { bi } = useTranslation();
  const navigate = useNavigate();
  const [apiError, setApiError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<ProblemFormValues>({
    resolver: zodResolver(problemSchema),
    defaultValues: {
      country: "Indonesia",
      domains: "food_security, climate",
      time_period: "2024-2026",
      require_human_approval: false,
    },
  });

  const docText = watch("document_text");

  const runMutation = useMutation({
    mutationFn: (vals: ProblemFormValues) =>
      intelligenceService.createAndRunAnalysis({
        problem_statement: vals.problem_statement,
        tenant_id: user?.organization.tenant_id || "default_tenant",
        project_id: "default_project",
        country: vals.country,
        regency: vals.regency,
        domains: vals.domains.split(",").map((s) => s.trim()).filter(Boolean),
        budget: vals.budget ? Number(vals.budget) : undefined,
        document_texts: vals.document_text ? [vals.document_text] : [],
        require_human_approval: vals.require_human_approval,
        idempotency_key: `idem-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`,
      }),
    onSuccess: (res) => {
      addToast({ title: bi("Analisis dimulai", "Analysis workflow started"), description: `Run ID: ${res.run_id}`, variant: "success" });
      navigate(`/app/intelligence/${res.run_id}/processing`);
    },
    onError: (err: NormalizedApiError) => {
      const msg = err.message || bi("Gagal memulai alur analisis.", "Failed to start workflow.");
      setApiError(msg);
      addToast({ title: bi("Analisis Gagal Dimulai", "Analysis Failed to Start"), description: msg, variant: "error" });
    },
  });

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-semibold text-[var(--pm-text)]">{bi("Analisis Keputusan Baru", "New Decision Analysis")}</h1>
        <p className="text-sm text-[var(--pm-text-muted)]">
          {bi(
            "01. Definisi Masalah — Tentukan ruang lingkup, wilayah, populasi terdampak, dan sumber pengetahuan sebelum analisis dijalankan",
            "01. Problem Definition — Define scope, geography, affected population, and knowledge sources before execution"
          )}
        </p>
      </div>

      {!docText?.trim() && (
        <Alert variant="warning" title={bi("Catatan Kecukupan Bukti", "Evidence Sufficiency Notice")}>
          No inline source excerpt provided. The workflow will rely solely on existing Knowledge Base records for this
          tenant; results may contain unvalidated hypotheses if evidence is sparse.
        </Alert>
      )}
      {apiError && <Alert variant="danger">{apiError}</Alert>}

      <Card>
        <CardHeader>
          <CardTitle>Structured Problem Definition</CardTitle>
          <CardDescription>Validated before dispatching to LangGraph multi-agent orchestration</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit((v) => runMutation.mutate(v))} className="space-y-4">
            <Textarea
              label="Main Problem Statement"
              placeholder="e.g., Penurunan produktivitas pertanian dan kerentanan ekonomi akibat risiko banjir..."
              error={errors.problem_statement?.message}
              {...register("problem_statement")}
            />
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <Input label="Country" error={errors.country?.message} {...register("country")} />
              <Input
                label="Geographic Scope"
                placeholder="Kabupaten Tasikmalaya"
                error={errors.regency?.message}
                {...register("regency")}
              />
              <Input
                label="Time Period"
                placeholder="2024-2026"
                error={errors.time_period?.message}
                {...register("time_period")}
              />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <Input
                label="Domains (comma-separated)"
                error={errors.domains?.message}
                {...register("domains")}
              />
              <Input
                label="Affected Population"
                placeholder="Petani kecil & rumah tangga pedesaan"
                error={errors.affected_population?.message}
                {...register("affected_population")}
              />
              <Input label="Budget Cap (optional)" type="number" step="0.1" {...register("budget")} />
            </div>
            <Textarea
              label="Analysis Objectives"
              placeholder="Identify structural drivers, evaluate policy gaps, and compare program portfolios."
              error={errors.objectives?.message}
              {...register("objectives")}
            />
            <Textarea
              label="Context / Knowledge Excerpt (optional)"
              placeholder="Paste relevant policy or field excerpt to include in NLP extraction..."
              {...register("document_text")}
            />
            <Checkbox
              label="Pause workflow for human approval before synthesis"
              checked={watch("require_human_approval")}
              onChange={(e) => setValue("require_human_approval", e.target.checked)}
            />
            <div className="flex justify-end pt-2">
              <Button type="submit" loading={isSubmitting || runMutation.isPending}>
                <Play className="h-4 w-4" />
                Run Decision Analysis
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
