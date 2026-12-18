import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import {
  ForgotPasswordPage,
  LoginPage,
  NotFoundPage,
  ProtectedRoute,
  RegisterPage,
  ResetPasswordPage,
} from "@/features/auth/AuthPages";
import { PlaceholderPage } from "@/features/common/PlaceholderPage";
import { AssistantPage } from "@/features/assistant/AssistantPage";
import { OverviewPage } from "@/features/dashboard/OverviewPage";
import { AccountSettingsPage } from "@/features/account/AccountSettingsPage";
import { AuditLogsPage } from "@/features/administration/audit-logs/AuditLogsPage";
import { AiEngineStudioPage } from "@/features/administration/ml-studio/AiEngineStudioPage";
import { MembersPage } from "@/features/administration/members/MembersPage";
import { OperationsCenterPage } from "@/features/operations-center/OperationsCenterPage";
import { ReportsArchivePage } from "@/features/reports/ReportsArchivePage";
import { NotificationsPage } from "@/features/administration/notifications/NotificationsPage";
import { OrganizationSettingsPage } from "@/features/administration/organization-settings/OrganizationSettingsPage";
import { ProjectMembersPage } from "@/features/administration/project-members/ProjectMembersPage";
import { RolesAndPermissionsPage } from "@/features/administration/roles/RolesAndPermissionsPage";
import { AnalysisLayout } from "@/features/intelligence/components/AnalysisLayout";
import { AnalysisCreatePage } from "@/features/intelligence/pages/AnalysisCreatePage";
import { AnalysisHistoryPage } from "@/features/intelligence/pages/AnalysisHistoryPage";
import {
  AnalysisOverviewPage,
  AnalysisProblemPage,
  AnalysisProcessingPage,
} from "@/features/intelligence/pages/AnalysisOverviewAndProcessingPage";
import { DecisionReportPage } from "@/features/intelligence/pages/DecisionReportPage";
import { KnowledgeGraphPage } from "@/features/intelligence/pages/KnowledgeGraphPage";
import { NlpFindingsPage } from "@/features/intelligence/pages/NlpFindingsPage";
import {
  InterventionDesignPage,
  PolicyAlignmentPage,
} from "@/features/intelligence/pages/PolicyAndInterventionPages";
import {
  PortfolioOptimizationPage,
  ProgramMatchingPage,
} from "@/features/intelligence/pages/ProgramAndPortfolioPages";
import { RootCausePage } from "@/features/intelligence/pages/RootCausePage";
import { SystemThinkingPage } from "@/features/intelligence/pages/SystemThinkingPage";
import { BasisPengetahuanPage } from "@/features/knowledge-base/BasisPengetahuanPage";
import { DocumentRepositoryPage } from "@/features/knowledge-base/DocumentRepositoryPage";
import { ExtractionPipelinePage } from "@/features/knowledge-base/ExtractionPipelinePage";
import { KnowledgeExplorerPage } from "@/features/knowledge-base/KnowledgeExplorerPage";
import { KnowledgeReviewPage } from "@/features/knowledge-base/KnowledgeReviewPage";
import { OrganizationPage } from "@/features/organization/OrganizationPage";
import { ProjectDetailPage, ProjectsListPage } from "@/features/projects/ProjectsPage";
import { LandingPage } from "@/features/public/LandingPage";

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />

      <Route
        path="/app"
        element={
          <ProtectedRoute>
            <AppShell />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/app/overview" replace />} />
        <Route
          path="assistant"
          element={
            <ProtectedRoute requiredPermissions={["overview:read"]}>
              <AssistantPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="overview"
          element={
            <ProtectedRoute requiredPermissions={["overview:read"]}>
              <OverviewPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="organization"
          element={
            <ProtectedRoute requiredPermissions={["overview:read"]}>
              <OrganizationPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="projects"
          element={
            <ProtectedRoute requiredPermissions={["projects:read"]}>
              <ProjectsListPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="projects/:projectId"
          element={
            <ProtectedRoute requiredPermissions={["projects:read"]}>
              <ProjectDetailPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="tasks"
          element={
            <ProtectedRoute requiredPermissions={["projects:read"]}>
              <PlaceholderPage title="My Tasks" sprint="Sprint 9B" description="Assigned reviews and analyses" />
            </ProtectedRoute>
          }
        />
        <Route
          path="knowledge"
          element={
            <ProtectedRoute requiredPermissions={["knowledge:read"]}>
              <BasisPengetahuanPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="knowledge/documents"
          element={
            <ProtectedRoute requiredPermissions={["knowledge:read"]}>
              <DocumentRepositoryPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="knowledge/extraction"
          element={
            <ProtectedRoute requiredPermissions={["knowledge:read"]}>
              <ExtractionPipelinePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="knowledge/review"
          element={
            <ProtectedRoute requiredPermissions={["knowledge:review"]}>
              <KnowledgeReviewPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="knowledge/explorer"
          element={
            <ProtectedRoute requiredPermissions={["knowledge:read"]}>
              <KnowledgeExplorerPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="operations"
          element={
            <ProtectedRoute requiredPermissions={["intelligence:read"]}>
              <OperationsCenterPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="intelligence/new"
          element={
            <ProtectedRoute requiredPermissions={["intelligence:write"]}>
              <AnalysisCreatePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="intelligence/history"
          element={
            <ProtectedRoute requiredPermissions={["intelligence:read"]}>
              <AnalysisHistoryPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="intelligence/:analysisId"
          element={
            <ProtectedRoute requiredPermissions={["intelligence:read"]}>
              <AnalysisLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<AnalysisOverviewPage />} />
          <Route path="overview" element={<AnalysisOverviewPage />} />
          <Route path="problem" element={<AnalysisProblemPage />} />
          <Route path="processing" element={<AnalysisProcessingPage />} />
          <Route path="findings" element={<NlpFindingsPage />} />
          <Route path="root-causes" element={<RootCausePage />} />
          <Route path="knowledge-graph" element={<KnowledgeGraphPage />} />
          <Route path="system-thinking" element={<SystemThinkingPage />} />
          <Route path="policy-alignment" element={<PolicyAlignmentPage />} />
          <Route path="interventions" element={<InterventionDesignPage />} />
          <Route path="program-matching" element={<ProgramMatchingPage />} />
          <Route path="portfolio" element={<PortfolioOptimizationPage />} />
          <Route path="report" element={<DecisionReportPage />} />
        </Route>
        <Route
          path="graph"
          element={
            <ProtectedRoute requiredPermissions={["intelligence:read"]}>
              <KnowledgeGraphPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="system-thinking"
          element={
            <ProtectedRoute requiredPermissions={["intelligence:read"]}>
              <PlaceholderPage title="System Thinking" sprint="Sprint 9C" description="Causal loop diagrams" />
            </ProtectedRoute>
          }
        />
        <Route
          path="sdg"
          element={
            <ProtectedRoute requiredPermissions={["policy:read"]}>
              <PlaceholderPage title="SDG Alignment" sprint="Sprint 9C" description="SDG Goal, Target & Indicator mapping" />
            </ProtectedRoute>
          }
        />
        <Route
          path="policies"
          element={
            <ProtectedRoute requiredPermissions={["policy:read"]}>
              <PlaceholderPage title="Policy Repository" sprint="Sprint 9C" description="National and regional policies" />
            </ProtectedRoute>
          }
        />
        <Route
          path="programs"
          element={
            <ProtectedRoute requiredPermissions={["programs:read"]}>
              <PlaceholderPage title="Program Registry" sprint="Sprint 9C" description="Institutional programs" />
            </ProtectedRoute>
          }
        />
        <Route
          path="program-matching"
          element={
            <ProtectedRoute requiredPermissions={["programs:read"]}>
              <PlaceholderPage title="Program Matching" sprint="Sprint 9C" description="Program-to-intervention matching" />
            </ProtectedRoute>
          }
        />
        <Route
          path="portfolio"
          element={
            <ProtectedRoute requiredPermissions={["programs:read"]}>
              <PlaceholderPage title="Portfolio Optimization" sprint="Sprint 9C" description="Budget-constrained optimization" />
            </ProtectedRoute>
          }
        />
        <Route
          path="reports"
          element={
            <ProtectedRoute requiredPermissions={["reports:read"]}>
              <ReportsArchivePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="members"
          element={
            <ProtectedRoute requiredPermissions={["admin:read", "members.read"]}>
              <MembersPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="roles"
          element={
            <ProtectedRoute requiredPermissions={["admin:read"]}>
              <RolesAndPermissionsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="settings"
          element={
            <ProtectedRoute requiredPermissions={["admin:read", "organization.update"]}>
              <OrganizationSettingsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="settings/profile"
          element={
            <ProtectedRoute>
              <AccountSettingsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="administration/projects/:projectId/members"
          element={
            <ProtectedRoute requiredPermissions={["admin:read", "members.read"]}>
              <ProjectMembersPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="administration/notifications"
          element={
            <ProtectedRoute>
              <NotificationsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="administration/audit-logs"
          element={
            <ProtectedRoute requiredPermissions={["admin:read", "audit.read"]}>
              <AuditLogsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="administration/ai-engine"
          element={
            <ProtectedRoute requiredPermissions={["admin:read"]}>
              <AiEngineStudioPage />
            </ProtectedRoute>
          }
        />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
