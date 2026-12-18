"""Centralized Agent Registry for the 10 POLICYMIND domain agents."""

from app.schemas.nlp.orchestration import AgentDefinitionSchema

AGENT_REGISTRY: list[AgentDefinitionSchema] = [
    AgentDefinitionSchema(
        agent_name="research_agent",
        role="Information Needs & Query Formulation",
        description="Identifies information needs and search queries from the user problem statement.",
        tools=["query_decomposition"],
        order=1,
    ),
    AgentDefinitionSchema(
        agent_name="nlp_agent",
        role="Document & Text Intelligence",
        description="Processes raw documents and extracts normalized chunks/claims via Sprint 3A-3E.",
        tools=["document_processor"],
        order=2,
    ),
    AgentDefinitionSchema(
        agent_name="knowledge_graph_agent",
        role="Knowledge Graph Retrieval",
        description="Resolves canonical Issue nodes and retrieves bounded graph context via Sprint 4A-4B.",
        tools=["kg_issue_resolver"],
        order=3,
    ),
    AgentDefinitionSchema(
        agent_name="root_cause_agent",
        role="Root Cause Analysis",
        description="Identifies symptoms, intermediate factors, and structural driver candidates via Sprint 5A.",
        tools=["root_cause_analyzer"],
        order=4,
    ),
    AgentDefinitionSchema(
        agent_name="system_thinking_agent",
        role="System Thinking & CLD",
        description="Maps system variables, polarity, and feedback loops via Sprint 5B.",
        tools=["system_thinking_analyzer"],
        order=5,
    ),
    AgentDefinitionSchema(
        agent_name="policy_alignment_agent",
        role="SDG & Policy Alignment",
        description="Assesses SDG targets, national/regional policies, gaps, and conflicts via Sprint 6A.",
        tools=["alignment_analyzer"],
        order=6,
    ),
    AgentDefinitionSchema(
        agent_name="intervention_agent",
        role="Intervention Design",
        description="Generates structured intervention points, alternatives, ToC, and MEL indicators via Sprint 6B.",
        tools=["intervention_designer"],
        order=7,
    ),
    AgentDefinitionSchema(
        agent_name="program_matching_agent",
        role="Program Discovery & Matching",
        description="Matches available programs in Program Registry and identifies coverage gaps via Sprint 7A.",
        tools=["program_matcher"],
        order=8,
    ),
    AgentDefinitionSchema(
        agent_name="portfolio_optimization_agent",
        role="Portfolio Optimization (OR-Tools)",
        description="Optimizes budget-constrained program combinations when budget is supplied via Sprint 7B.",
        tools=["portfolio_optimizer"],
        order=9,
    ),
    AgentDefinitionSchema(
        agent_name="evaluation_agent",
        role="Evidence Validation & Consistency Audit",
        description="Audits upstream validation statuses, missing evidence, and cross-engine traceability.",
        tools=["evidence_consistency_auditor"],
        order=10,
    ),
]


def list_registered_agents() -> list[AgentDefinitionSchema]:
    return list(AGENT_REGISTRY)
