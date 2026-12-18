"""Centralized Tool Registry mapping agent tools to Sprint 3A-7B engines."""

from app.schemas.nlp.orchestration import ToolDefinitionSchema

TOOL_REGISTRY: list[ToolDefinitionSchema] = [
    ToolDefinitionSchema(
        tool_name="query_decomposition",
        domain_sprint="Sprint 8A",
        description="Decomposes problem statement into structured search queries.",
        input_schema="OrchestrationState",
        output_schema="list[str]",
    ),
    ToolDefinitionSchema(
        tool_name="document_processor",
        domain_sprint="Sprint 3A",
        description="Ingests and normalizes plain-text documents into provenance-preserving chunks.",
        input_schema="list[str]",
        output_schema="list[DocumentID]",
    ),
    ToolDefinitionSchema(
        tool_name="kg_issue_resolver",
        domain_sprint="Sprint 4A/4B",
        description="Resolves canonical Issue nodes in Knowledge Graph.",
        input_schema="issue_id | problem_statement",
        output_schema="GraphNodeSchema",
    ),
    ToolDefinitionSchema(
        tool_name="root_cause_analyzer",
        domain_sprint="Sprint 5A",
        description="Runs bounded upstream RCA and evidence assessment.",
        input_schema="RootCauseAnalyzeRequest",
        output_schema="RootCauseReportSchema",
    ),
    ToolDefinitionSchema(
        tool_name="system_thinking_analyzer",
        domain_sprint="Sprint 5B",
        description="Runs CLD variable extraction and feedback loop detection.",
        input_schema="SystemThinkingAnalyzeRequest",
        output_schema="SystemThinkingReportSchema",
    ),
    ToolDefinitionSchema(
        tool_name="alignment_analyzer",
        domain_sprint="Sprint 6A",
        description="Runs SDG & Policy alignment, gap, and conflict analysis.",
        input_schema="AlignmentAnalyzeRequest",
        output_schema="AlignmentReportSchema",
    ),
    ToolDefinitionSchema(
        tool_name="intervention_designer",
        domain_sprint="Sprint 6B",
        description="Generates intervention points, alternatives, ToC, and MEL indicators.",
        input_schema="InterventionAnalyzeRequest",
        output_schema="InterventionReportSchema",
    ),
    ToolDefinitionSchema(
        tool_name="program_matcher",
        domain_sprint="Sprint 7A",
        description="Matches Program Registry entries and detects coverage gaps.",
        input_schema="ProgramMatchAnalyzeRequest",
        output_schema="ProgramIntelligenceReportSchema",
    ),
    ToolDefinitionSchema(
        tool_name="portfolio_optimizer",
        domain_sprint="Sprint 7B",
        description="Solves budget-constrained maximum coverage via OR-Tools CP-SAT.",
        input_schema="PortfolioAnalyzeRequest",
        output_schema="PortfolioReportSchema",
    ),
    ToolDefinitionSchema(
        tool_name="evidence_consistency_auditor",
        domain_sprint="Sprint 8A",
        description="Validates provenance, upstream validation_status, and cross-agent consistency.",
        input_schema="OrchestrationState",
        output_schema="dict[str, Any]",
    ),
]


def list_registered_tools() -> list[ToolDefinitionSchema]:
    return list(TOOL_REGISTRY)
