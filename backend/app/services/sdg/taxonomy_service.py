"""SDG Taxonomy query service."""

from sqlalchemy.orm import Session

from app.repositories.sdg_repository import SDGRepository
from app.schemas.nlp.alignment import (
    SDGFrameworkSchema,
    SDGGoalSchema,
    SDGIndicatorSchema,
    SDGTargetSchema,
)
from app.services.sdg.framework_importer import SDGImportError


class SDGTaxonomyService:
    """Provides read access to versioned SDG frameworks, goals, targets, and indicators."""

    def __init__(self, db: Session) -> None:
        self.repo = SDGRepository(db)

    def list_frameworks(self) -> list[SDGFrameworkSchema]:
        return self.repo.list_frameworks()

    def list_goals(self, framework_version: str | None = None) -> list[SDGGoalSchema]:
        return self.repo.list_goals(framework_version=framework_version)

    def list_targets(self, goal_id: str) -> list[SDGTargetSchema]:
        if self.repo.get_goal(goal_id) is None:
            raise SDGImportError("SDG_GOAL_NOT_FOUND", f"SDG Goal '{goal_id}' not found.", 404)
        return self.repo.list_targets_by_goal(goal_id)

    def list_indicators(self, target_id: str) -> list[SDGIndicatorSchema]:
        if self.repo.get_target(target_id) is None:
            raise SDGImportError("SDG_TARGET_NOT_FOUND", f"SDG Target '{target_id}' not found.", 404)
        return self.repo.list_indicators_by_target(target_id)
