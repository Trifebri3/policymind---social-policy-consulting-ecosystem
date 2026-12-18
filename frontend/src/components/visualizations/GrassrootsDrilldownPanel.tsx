import React, { useEffect, useState } from "react";
import { AlertTriangle, ChevronRight, ExternalLink, GitBranch, Layers, ShieldAlert, Sparkles } from "lucide-react";
import { Alert, Badge, Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useTranslation } from "@/lib/i18n";

export interface GrassrootsNode {
  id: string;
  level: string;
  title: string;
  domain: string;
  summary: string;
  children?: GrassrootsNode[];
}

export interface DeepPredictionResult {
  model_source: string;
  topic_label: string;
  predicted_domains: Array<{ domain: string; score: number; is_primary: boolean }>;
  shared_root_causes: Array<{
    root_cause: string;
    solves_issues: string[];
    cross_domains: string[];
  }>;
  grassroots_tree: GrassrootsNode;
  recommended_programs: Array<{
    name: string;
    objective: string;
    beneficiaries: string;
    budget_idr: number;
    duration_months: number;
    partners: string;
    expected_impact: string;
  }>;
  second_order_risks: Array<{
    new_problem: string;
    trigger: string;
    severity: string;
    time_horizon: string;
    affected_domains: string[];
    mitigation: string;
  }>;
  matched_evidence: Array<{
    record_id: string;
    title: string;
    domain: string;
    geographic_scope: string;
    source_name: string;
    source_url: string;
    publication_date: string;
    validation_status: string;
    source_type: string;
  }>;
  governance_warning: string;
}

interface Props {
  data: DeepPredictionResult | null;
  loading?: boolean;
}

export const GrassrootsDrilldownPanel: React.FC<Props> = ({ data, loading }) => {
  const { bi } = useTranslation();
  const [path, setPath] = useState<GrassrootsNode[]>([]);

  useEffect(() => {
    if (data?.grassroots_tree) {
      setPath([data.grassroots_tree]);
    }
  }, [data]);

  if (loading) {
    return (
      <div className="rounded-2xl border border-[var(--pm-border)] bg-white p-6 text-sm text-[#5b7876]">
        {bi("Memprediksi akar masalah sampai tingkat grassroots dan risiko lanjutan...", "Predicting grassroots root causes and second-order risks...")}
      </div>
    );
  }

  if (!data) {
    return null;
  }

  const currentNode = path[path.length - 1] || data.grassroots_tree;
  const children = currentNode.children || [];

  return (
    <div className="space-y-4">
      {/* 1. Predicted Domains from Trained Model */}
      <Card>
        <CardHeader className="pb-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <CardTitle className="text-sm flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-[#0f766e]" />
              {bi("Prediksi Domain Lintas Sektor (Model Terlatih 3.359 Record)", "Cross-Domain Prediction (Trained on 3,359 Records)")}
            </CardTitle>
            <Badge variant="info">{data.model_source}</Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex flex-wrap gap-2">
            {data.predicted_domains.map((d) => (
              <div
                key={d.domain}
                className="flex items-center gap-2 rounded-xl border border-[#cbe2de] bg-[#f7fbfa] px-3 py-1.5 text-xs"
              >
                <span className="font-bold text-[#0b3b3c] uppercase">{d.domain.replace("_", " ")}</span>
                <span className="rounded-md bg-[#0f766e] text-white px-1.5 py-0.5 font-semibold">
                  {(d.score * 100).toFixed(1)}%
                </span>
              </div>
            ))}
          </div>

          {/* Shared Root Causes */}
          {data.shared_root_causes.map((src, i) => (
            <div key={i} className="rounded-xl border border-[#bbf7d0] bg-[#f0fdf4] p-3 text-xs space-y-1.5">
              <p className="font-bold text-[#14532d]">
                {bi("Akar Masalah Bersama (Satu Solusi Menyelesaikan Banyak Isu):", "Shared Root Cause (One Solution Resolves Multiple Issues):")}
              </p>
              <p className="text-[#166534] font-medium">{src.root_cause}</p>
              <div className="flex flex-wrap gap-1.5 pt-1">
                {src.solves_issues.map((iss) => (
                  <Badge key={iss} variant="success">✓ {iss}</Badge>
                ))}
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* 2. Interactive Multi-Level Grassroots Drill-Down */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm flex items-center gap-2">
            <GitBranch className="h-4 w-4 text-[#0f766e]" />
            {bi("Penelusuran Bertingkat sampai ke Grassroots (Klik untuk Memperinci)", "Multi-Level Grassroots Drill-Down (Click to Expand)")}
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {/* Breadcrumbs */}
          <div className="flex flex-wrap items-center gap-1 text-xs bg-[#f7fbfa] p-2 rounded-xl border border-[var(--pm-border)]">
            {path.map((node, idx) => (
              <React.Fragment key={node.id}>
                {idx > 0 && <ChevronRight className="h-3.5 w-3.5 text-[#5b7876]" />}
                <button
                  type="button"
                  onClick={() => setPath(path.slice(0, idx + 1))}
                  className={`px-2 py-1 rounded-lg font-semibold transition ${
                    idx === path.length - 1
                      ? "bg-[#0f766e] text-white"
                      : "text-[#0b3b3c] hover:bg-[#e2efed]"
                  }`}
                >
                  {node.level.split("•")[0].trim()}: {node.title.slice(0, 32)}{node.title.length > 32 ? "…" : ""}
                </button>
              </React.Fragment>
            ))}
          </div>

          {/* Active Node Card */}
          <div className="rounded-xl border-2 border-[#0f766e] bg-white p-4 space-y-1.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <Badge variant="default">{currentNode.level}</Badge>
              <Badge variant="info">{currentNode.domain}</Badge>
            </div>
            <h4 className="text-base font-bold text-[#0b3b3c]">{currentNode.title}</h4>
            <p className="text-sm text-[#5b7876]">{currentNode.summary}</p>
          </div>

          {/* Children (Drill-down options) */}
          {children.length > 0 ? (
            <div className="space-y-2">
              <p className="text-xs font-semibold text-[#5b7876] flex items-center gap-1.5">
                <Layers className="h-3.5 w-3.5 text-[#0f766e]" />
                {bi("Klik salah satu sub-masalah di bawah untuk menelusuri detail lebih dalam:", "Click any sub-problem below to drill down further:")}
              </p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {children.map((ch) => (
                  <button
                    key={ch.id}
                    type="button"
                    onClick={() => setPath([...path, ch])}
                    className="text-left rounded-xl border border-[var(--pm-border)] bg-[#f7fbfa] hover:border-[#0f766e] hover:bg-white p-3 transition shadow-sm group"
                  >
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <span className="text-[11px] font-bold text-[#0f766e]">{ch.level}</span>
                      <ChevronRight className="h-4 w-4 text-[#0f766e] group-hover:translate-x-0.5 transition" />
                    </div>
                    <p className="text-sm font-bold text-[#0b3b3c]">{ch.title}</p>
                    <p className="text-xs text-[#5b7876] mt-1">{ch.summary}</p>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <Alert variant="success" title={bi("Titik Akar Grassroots Tercapai", "Grassroots Level Reached")}>
              {bi(
                "Anda sudah berada pada detail masalah paling mikro di lapangan. Masalah ini siap ditangani oleh program pada Tahap 4 (Rencanakan).",
                "You have reached the finest grassroots field issue, ready for program planning in Step 4."
              )}
            </Alert>
          )}
        </CardContent>
      </Card>

      {/* 3. Second-Order Problem / Risk Predictor */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm flex items-center gap-2 text-[#9a3412]">
            <ShieldAlert className="h-4 w-4 text-[#ea580c]" />
            {bi("Prediksi Masalah Baru yang Mungkin Timbul dari Program (Antisipasi Dini)", "Predicted Second-Order Problems Caused by Interventions")}
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {data.second_order_risks.map((risk, idx) => (
              <div key={idx} className="rounded-xl border border-[#fed7aa] bg-[#fff7ed] p-3.5 text-xs space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-[#9a3412] flex items-center gap-1.5">
                    <AlertTriangle className="h-3.5 w-3.5" />
                    {risk.new_problem}
                  </span>
                  <Badge variant="warning">{risk.severity}</Badge>
                </div>
                <p className="text-[#7c2d12]"><strong>{bi("Pemicu:", "Trigger:")}</strong> {risk.trigger}</p>
                <p className="text-[#7c2d12]"><strong>{bi("Horizon:", "Horizon:")}</strong> {risk.time_horizon}</p>
                <div className="rounded-lg bg-white/80 border border-[#fed7aa] p-2 text-[#0b3b3c]">
                  <strong>{bi("Mitigasi Pencegahan:", "Preventive Mitigation:")}</strong> {risk.mitigation}
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* 4. Matched Real Evidence from 3,359 Scraped Records */}
      {data.matched_evidence.length > 0 && (
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">
              {bi("Referensi Kajian & Berita Terkait (dari 3.359 Korpus Terindeks)", "Matched Research & News Evidence (from 3,359 Indexed Records)")}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {data.matched_evidence.map((ev) => (
              <div key={ev.record_id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--pm-border)] p-2.5 text-xs">
                <div className="min-w-0 flex-1">
                  <p className="font-semibold text-[#0b3b3c] truncate">{ev.title}</p>
                  <p className="text-[#5b7876]">
                    {ev.source_name} • {ev.geographic_scope} • {ev.publication_date} • <span className="uppercase font-medium">{ev.validation_status}</span>
                  </p>
                </div>
                <a
                  href={ev.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-[#0f766e] font-semibold hover:underline shrink-0"
                >
                  {bi("Sumber", "Source")} <ExternalLink className="h-3 w-3" />
                </a>
              </div>
            ))}
            <p className="text-[11px] text-[#5b7876] pt-1">{data.governance_warning}</p>
          </CardContent>
        </Card>
      )}
    </div>
  );
};
