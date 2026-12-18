"""Idempotent, version-preserving importer for official UN SDG taxonomy metadata."""

import uuid

from sqlalchemy.orm import Session

from app.db.models import (
    SDGFrameworkRecord,
    SDGGoalRecord,
    SDGIndicatorRecord,
    SDGTargetRecord,
)
from app.repositories.sdg_repository import SDGRepository
from app.schemas.nlp.alignment import SDGFrameworkImportRequest, SDGFrameworkSchema


class SDGImportError(Exception):
    """Raised when SDG taxonomy import payload is malformed or inconsistent."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


def import_sdg_framework(db: Session, payload: SDGFrameworkImportRequest) -> tuple[SDGFrameworkSchema, bool]:
    """Import an SDG framework version idempotently without overwriting historical versions.

    Returns (framework_schema, created_new).
    """
    repo = SDGRepository(db)
    existing = repo.get_framework_by_version(payload.framework_version)
    if existing is not None:
        all_fws = repo.list_frameworks()
        matched = next(f for f in all_fws if f.framework_id == existing.framework_id)
        return matched, False

    seen_goals: set[str] = set()
    seen_targets: set[str] = set()
    seen_indicators: set[str] = set()
    for g in payload.goals:
        if g.goal_code in seen_goals:
            raise SDGImportError("DUPLICATE_GOAL_CODE", f"Duplicate goal_code '{g.goal_code}' in import payload.")
        seen_goals.add(g.goal_code)
        for t in g.targets:
            if t.target_code in seen_targets:
                raise SDGImportError("DUPLICATE_TARGET_CODE", f"Duplicate target_code '{t.target_code}' in import payload.")
            seen_targets.add(t.target_code)
            for ind in t.indicators:
                if ind.indicator_code in seen_indicators:
                    raise SDGImportError(
                        "DUPLICATE_INDICATOR_CODE",
                        f"Duplicate indicator_code '{ind.indicator_code}' in import payload.",
                    )
                seen_indicators.add(ind.indicator_code)

    fw_id = f"SDGFW-{uuid.uuid4().hex[:10].upper()}"
    fw = SDGFrameworkRecord(
        framework_id=fw_id,
        name=payload.name,
        framework_version=payload.framework_version,
        publishing_organization=payload.publishing_organization,
        publication_date=payload.publication_date,
        effective_from=payload.effective_from,
        effective_to=payload.effective_to,
        source_url=payload.source_url,
        retrieval_date=payload.retrieval_date,
        language=payload.language,
        change_history_json=[{"action": "imported", "version": payload.framework_version}],
    )
    db.add(fw)

    for g in payload.goals:
        g_id = f"SDGG-{uuid.uuid4().hex[:10].upper()}"
        db.add(
            SDGGoalRecord(
                goal_id=g_id,
                framework_id=fw_id,
                goal_code=g.goal_code,
                goal_number=g.goal_number,
                title=g.title,
                description=g.description,
                labels_json=g.labels,
                source_reference=g.source_reference,
            )
        )
        for t in g.targets:
            t_id = f"SDGT-{uuid.uuid4().hex[:10].upper()}"
            db.add(
                SDGTargetRecord(
                    target_id=t_id,
                    goal_id=g_id,
                    framework_id=fw_id,
                    target_code=t.target_code,
                    title=t.title,
                    description=t.description,
                    labels_json=t.labels,
                    source_reference=t.source_reference,
                )
            )
            for ind in t.indicators:
                db.add(
                    SDGIndicatorRecord(
                        indicator_id=f"SDGI-{uuid.uuid4().hex[:10].upper()}",
                        target_id=t_id,
                        framework_id=fw_id,
                        indicator_code=ind.indicator_code,
                        title=ind.title,
                        tier=ind.tier,
                        unit=ind.unit,
                        source_reference=ind.source_reference,
                    )
                )

    db.commit()
    db.refresh(fw)
    return (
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
            goal_count=len(payload.goals),
            created_at=fw.created_at,
        ),
        True,
    )


def get_official_un_sdg_sample_payload(version: str = "UN-SDG-2015-v1") -> SDGFrameworkImportRequest:
    """Return official UN SDG Resolution A/RES/70/1 metadata subset for deterministic seeding."""
    return SDGFrameworkImportRequest(
        name="Transforming our world: the 2030 Agenda for Sustainable Development",
        framework_version=version,
        publishing_organization="United Nations General Assembly",
        publication_date="2015-09-25",
        effective_from="2016-01-01",
        source_url="https://sdgs.un.org/2030agenda",
        language="en",
        goals=[
            {
                "goal_code": "SDG_01",
                "goal_number": 1,
                "title": "No Poverty",
                "description": "End poverty in all its forms everywhere",
                "source_reference": "UN A/RES/70/1",
                "targets": [
                    {
                        "target_code": "1.2",
                        "title": "By 2030, reduce at least by half the proportion of men, women and children of all ages living in poverty in all its dimensions according to national definitions",
                        "source_reference": "UN IAEG-SDGs",
                        "indicators": [
                            {
                                "indicator_code": "1.2.1",
                                "title": "Proportion of population living below the national poverty line, by sex and age",
                                "tier": "Tier I",
                                "unit": "percentage",
                                "source_reference": "UN Global Indicator Framework",
                            }
                        ],
                    }
                ],
            },
            {
                "goal_code": "SDG_02",
                "goal_number": 2,
                "title": "Zero Hunger",
                "description": "End hunger, achieve food security and improved nutrition and promote sustainable agriculture",
                "source_reference": "UN A/RES/70/1",
                "targets": [
                    {
                        "target_code": "2.1",
                        "title": "By 2030, end hunger and ensure access by all people, in particular the poor and people in vulnerable situations, including infants, to safe, nutritious and sufficient food all year round",
                        "source_reference": "UN IAEG-SDGs",
                        "indicators": [
                            {
                                "indicator_code": "2.1.2",
                                "title": "Prevalence of moderate or severe food insecurity in the population, based on the Food Insecurity Experience Scale (FIES)",
                                "tier": "Tier I",
                                "unit": "percentage",
                                "source_reference": "FAO / UN Global Indicator Framework",
                            }
                        ],
                    },
                    {
                        "target_code": "2.3",
                        "title": "By 2030, double the agricultural productivity and incomes of small-scale food producers, in particular women, indigenous peoples, family farmers, pastoralists and fishers",
                        "source_reference": "UN IAEG-SDGs",
                        "indicators": [
                            {
                                "indicator_code": "2.3.1",
                                "title": "Volume of production per labour unit by classes of farming/pastoral/forestry enterprise size",
                                "tier": "Tier II",
                                "unit": "output_per_labour_unit",
                                "source_reference": "FAO / UN Global Indicator Framework",
                            }
                        ],
                    },
                ],
            },
            {
                "goal_code": "SDG_06",
                "goal_number": 6,
                "title": "Clean Water and Sanitation",
                "description": "Ensure availability and sustainable management of water and sanitation for all",
                "source_reference": "UN A/RES/70/1",
                "targets": [
                    {
                        "target_code": "6.4",
                        "title": "By 2030, substantially increase water-use efficiency across all sectors and ensure sustainable withdrawals and supply of freshwater to address water scarcity",
                        "source_reference": "UN IAEG-SDGs",
                        "indicators": [
                            {
                                "indicator_code": "6.4.2",
                                "title": "Level of water stress: freshwater withdrawal as a proportion of available freshwater resources",
                                "tier": "Tier I",
                                "unit": "percentage",
                                "source_reference": "FAO AQUASTAT",
                            }
                        ],
                    }
                ],
            },
            {
                "goal_code": "SDG_13",
                "goal_number": 13,
                "title": "Climate Action",
                "description": "Take urgent action to combat climate change and its impacts",
                "source_reference": "UN A/RES/70/1",
                "targets": [
                    {
                        "target_code": "13.1",
                        "title": "Strengthen resilience and adaptive capacity to climate-related hazards and natural disasters in all countries",
                        "source_reference": "UN IAEG-SDGs",
                        "indicators": [
                            {
                                "indicator_code": "13.1.1",
                                "title": "Number of deaths, missing persons and directly affected persons attributed to disasters per 100,000 population",
                                "tier": "Tier I",
                                "unit": "per_100k",
                                "source_reference": "UNDRR",
                            }
                        ],
                    }
                ],
            },
        ],
    )
