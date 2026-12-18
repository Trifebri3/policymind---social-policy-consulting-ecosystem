"""Central Metric & Evaluator Registry for Sprint 8C."""

from dataclasses import dataclass, field
from typing import Callable


@dataclass(frozen=True)
class MetricDefinition:
    name: str
    description: str
    unit: str = "score"
    higher_is_better: bool = True


@dataclass(frozen=True)
class EvaluatorSpec:
    name: str
    domain: str
    description: str
    metrics: list[str] = field(default_factory=list)


METRIC_CATALOG: dict[str, MetricDefinition] = {
    "classification_precision": MetricDefinition("classification_precision", "Macro precision across issue labels"),
    "classification_recall": MetricDefinition("classification_recall", "Macro recall across issue labels"),
    "macro_f1": MetricDefinition("macro_f1", "Unweighted mean F1 across all classes"),
    "micro_f1": MetricDefinition("micro_f1", "Global micro-averaged F1 across predictions"),
    "weighted_f1": MetricDefinition("weighted_f1", "Support-weighted F1 across classes"),
    "hamming_loss": MetricDefinition("hamming_loss", "Fraction of wrong labels", unit="loss", higher_is_better=False),
    "ner_exact_span_f1": MetricDefinition("ner_exact_span_f1", "Exact span & type F1 for NER"),
    "relation_f1": MetricDefinition("relation_f1", "Exact triple F1 for relation extraction"),
    "evidence_attribution_accuracy": MetricDefinition("evidence_attribution_accuracy", "Accuracy of claim-source attribution"),
    "grounding_support_rate": MetricDefinition("grounding_support_rate", "Fraction of statements supported by cited evidence"),
    "consistency_pass_rate": MetricDefinition("consistency_pass_rate", "Fraction of cross-agent consistency checks passing"),
    "precision_at_k": MetricDefinition("precision_at_k", "Program matching Precision@K"),
    "recall_at_k": MetricDefinition("recall_at_k", "Program matching Recall@K"),
    "solver_optimality_match": MetricDefinition("solver_optimality_match", "OR-Tools vs brute-force exact match (1.0 = exact)"),
    "loop_detection_f1": MetricDefinition("loop_detection_f1", "Feedback loop detection F1 against reviewed graph"),
    "workflow_completion_rate": MetricDefinition("workflow_completion_rate", "Rate of workflows completing without unhandled failure"),
    "end_to_end_latency_ms": MetricDefinition("end_to_end_latency_ms", "Total execution latency in ms", unit="ms", higher_is_better=False),
}


class EvaluatorRegistry:
    """Registry of available domain evaluators and their callable implementations."""

    def __init__(self) -> None:
        self._evaluators: dict[str, tuple[EvaluatorSpec, Callable[..., dict[str, float]]]] = {}

    def register(
        self,
        spec: EvaluatorSpec,
        fn: Callable[..., dict[str, float]],
    ) -> None:
        self._evaluators[spec.name] = (spec, fn)

    def get(self, name: str) -> tuple[EvaluatorSpec, Callable[..., dict[str, float]]] | None:
        return self._evaluators.get(name)

    def list_specs(self) -> list[EvaluatorSpec]:
        return [spec for spec, _ in self._evaluators.values()]
