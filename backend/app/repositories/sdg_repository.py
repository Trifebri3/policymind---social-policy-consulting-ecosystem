"""SQLAlchemy repository for versioned UN SDG Frameworks, Goals, Targets, and Indicators."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    SDGFrameworkRecord,
    SDGGoalRecord,
    SDGIndicatorRecord,
    SDGTargetRecord,
)
from app.schemas.nlp.alignment import (
    SDGFrameworkSchema,
    SDGGoalSchema,
    SDGIndicatorSchema,
    SDGTargetSchema,
)


class SDGRepository:
    """Persists and queries versioned SDG taxonomy records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_framework_by_version(self, framework_version: str) -> SDGFrameworkRecord | None:
        return self.db.execute(
            select(SDGFrameworkRecord).where(SDGFrameworkRecord.framework_version == framework_version)
        ).scalar_one_or_none()

    def list_frameworks(self) -> list[SDGFrameworkSchema]:
        rows = self.db.execute(
            select(SDGFrameworkRecord).order_by(SDGFrameworkRecord.created_at.desc())
        ).scalars().all()
        out: list[SDGFrameworkSchema] = []
        for fw in rows:
            g_cnt = self.db.execute(
                select(func.count(SDGGoalRecord.id)).where(SDGGoalRecord.framework_id == fw.framework_id)
            ).scalar_one()
            out.append(
                SDGFrameworkSchema(
                    framework_id=fw.framework_id,
                    name=fw.name,
                    framework_version=fw.framework_version,
                    publishing_organization=fw.publishing_organization,
                    publication_date=fw.publication_date,
                    effective_from=fw.effective_from,
                    effective_to=fw.effective_to,
                    source_url=fw.source_url,
                    retrieval_date=fw.retrieval_date,
                    language=fw.language,
                    goal_count=g_cnt,
                    created_at=fw.created_at,
                )
            )
        return out

    def list_goals(self, framework_version: str | None = None) -> list[SDGGoalSchema]:
        stmt = select(SDGGoalRecord)
        if framework_version:
            fw = self.get_framework_by_version(framework_version)
            if fw is None:
                return []
            stmt = stmt.where(SDGGoalRecord.framework_id == fw.framework_id)
        rows = self.db.execute(stmt.order_by(SDGGoalRecord.goal_number.asc())).scalars().all()
        return [
            SDGGoalSchema(
                goal_id=r.goal_id,
                framework_id=r.framework_id,
                goal_code=r.goal_code,
                goal_number=r.goal_number,
                title=r.title,
                description=r.description,
                labels=dict(r.labels_json),
                source_reference=r.source_reference,
            )
            for r in rows
        ]

    def get_goal(self, goal_id: str) -> SDGGoalRecord | None:
        return self.db.execute(select(SDGGoalRecord).where(SDGGoalRecord.goal_id == goal_id)).scalar_one_or_none()

    def list_targets_by_goal(self, goal_id: str) -> list[SDGTargetSchema]:
        rows = self.db.execute(
            select(SDGTargetRecord)
            .where(SDGTargetRecord.goal_id == goal_id)
            .order_by(SDGTargetRecord.target_code.asc())
        ).scalars().all()
        return [
            SDGTargetSchema(
                target_id=r.target_id,
                goal_id=r.goal_id,
                framework_id=r.framework_id,
                target_code=r.target_code,
                title=r.title,
                description=r.description,
                labels=dict(r.labels_json),
                source_reference=r.source_reference,
            )
            for r in rows
        ]

    def list_targets_by_framework(self, framework_id: str) -> list[SDGTargetSchema]:
        rows = self.db.execute(
            select(SDGTargetRecord)
            .where(SDGTargetRecord.framework_id == framework_id)
            .order_by(SDGTargetRecord.target_code.asc())
        ).scalars().all()
        return [
            SDGTargetSchema(
                target_id=r.target_id,
                goal_id=r.goal_id,
                framework_id=r.framework_id,
                target_code=r.target_code,
                title=r.title,
                description=r.description,
                labels=dict(r.labels_json),
                source_reference=r.source_reference,
            )
            for r in rows
        ]

    def get_target(self, target_id: str) -> SDGTargetRecord | None:
        return self.db.execute(
            select(SDGTargetRecord).where(SDGTargetRecord.target_id == target_id)
        ).scalar_one_or_none()

    def list_indicators_by_target(self, target_id: str) -> list[SDGIndicatorSchema]:
        rows = self.db.execute(
            select(SDGIndicatorRecord)
            .where(SDGIndicatorRecord.target_id == target_id)
            .order_by(SDGIndicatorRecord.indicator_code.asc())
        ).scalars().all()
        return [
            SDGIndicatorSchema(
                indicator_id=r.indicator_id,
                target_id=r.target_id,
                framework_id=r.framework_id,
                indicator_code=r.indicator_code,
                title=r.title,
                tier=r.tier,
                unit=r.unit,
                source_reference=r.source_reference,
            )
            for r in rows
        ]
