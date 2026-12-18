export type KnowledgeLayer =
  | "raw_source"
  | "extracted_candidate"
  | "reviewed_knowledge"
  | "trusted_knowledge";

export interface OrganizationProfile {
  id: string;
  name: string;
  code: string;
  organization_type: string;
  country: string;
  geographic_scope: string;
  description: string;
  primary_domains: string[];
  policy_priorities: string[];
  sdg_priorities: string[];
  status: "active" | "inactive";
  is_demo_data?: boolean;
}

export type ProjectStatus = "draft" | "active" | "on_hold" | "completed" | "archived";

export interface ProjectRecord {
  id: string;
  organization_id: string;
  name: string;
  code: string;
  description: string;
  domain: string;
  geographic_scope: string;
  objectives: string[];
  sdg_priorities: string[];
  start_date: string | null;
  end_date: string | null;
  project_manager: string;
  members: string[];
  status: ProjectStatus;
  is_demo_data?: boolean;
}

export interface DocumentSummaryItem {
  document_id: string;
  filename: string | null;
  file_type: string;
  mime_type: string;
  file_size_bytes: number;
  language: string;
  source_type: string;
  validation_status: string;
  extraction_status: string;
  page_count: number | null;
  created_at: string;
}

export interface PaginatedDocumentsResponse {
  items: DocumentSummaryItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface DocumentUploadResponse {
  document: DocumentSummaryItem & { chunk_count: number };
  is_duplicate: boolean;
}

export interface KnowledgeStatistics {
  by_layer: Record<string, number>;
  by_item_type: Record<string, number>;
  by_publication_status: Record<string, number>;
  by_sync_status: Record<string, number>;
  raw_documents_count: number;
  candidate_entities_count: number;
  candidate_relations_count: number;
  candidate_claims_count: number;
}

export interface ReviewQueueItem {
  record_id: string;
  item_type: string;
  summary: string;
  review_status: string;
  verification_status: string;
  source_type: string;
  created_at: string;
}

export interface ReviewQueueResponse {
  items: ReviewQueueItem[];
  total: number;
  page: number;
  page_size: number;
}

export type ExtractionJobStatus =
  | "queued"
  | "processing"
  | "completed"
  | "partially_completed"
  | "failed"
  | "cancelled";

export interface ExtractionJobItem {
  job_id: string;
  document_id: string;
  document_name: string;
  stage: string;
  status: ExtractionJobStatus;
  submitted_at: string;
  completed_at: string | null;
  error_detail: string | null;
  is_demo_data?: boolean;
}
