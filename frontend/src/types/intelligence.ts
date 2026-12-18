export interface WorkflowRunState {
  run_id: string;
  tenant_id: string;
  project_id: string;
  workflow_version: string;
  problem_statement: string;
  issue_id?: string | null;
  country?: string;
  province?: string | null;
  regency?: string | null;
  domains: string[];
  budget?: number | null;
  status: string;
  current_step: string;
  completed_nodes: string[];
  failed_nodes: string[];
  blocked_nodes: string[];
  pending_reviews: string[];
  errors: string[];
  root_cause_analysis_id?: string | null;
  system_thinking_analysis_id?: string | null;
  alignment_analysis_id?: string | null;
  intervention_analysis_id?: string | null;
  program_match_analysis_id?: string | null;
  portfolio_analysis_id?: string | null;
  document_ids?: string[];
  kg_node_ids?: string[];
  artifact_refs?: Array<{
    artifact_type: string;
    artifact_id: string;
    validation_status: string;
    source_type: string;
    summary: string;
  }>;
  evidence_validation_warnings: string[];
}

export interface OrchestrationRunResponse {
  run_id: string;
  status: string;
  current_step: string;
  approval_status: string;
  created_at: string;
  updated_at: string;
  state: WorkflowRunState;
}

export interface CreateAnalysisPayload {
  problem_statement: string;
  tenant_id?: string;
  project_id?: string;
  country?: string;
  regency?: string;
  domains?: string[];
  document_texts?: string[];
  budget?: number;
  require_human_approval?: boolean;
  idempotency_key?: string;
}

export interface GraphNodeItem {
  id: string;
  canonical_name: string;
  node_type: string;
  domain?: string | null;
  validation_status: string;
  source_type: string;
}

export interface GraphEdgeItem {
  relationship_id: string;
  source_node_id: string;
  target_node_id: string;
  relationship_type: string;
  document_id?: string | null;
  evidence_id?: string | null;
  causal_status?: string;
  validation_status: string;
}
