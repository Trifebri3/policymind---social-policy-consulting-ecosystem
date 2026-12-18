"""Adaptive Context & Clarification Resolver for PolicyMind Assistant."""

import re
from dataclasses import dataclass, field
from typing import Any

DOMAIN_KEYWORDS: dict[str, tuple[str, ...]] = {
    "climate": ("banjir", "iklim", "kekeringan", "cuaca", "flood", "climate", "drought", "bencana"),
    "environment": ("deforestasi", "hutan", "sungai", "das", "lingkungan", "sampah", "deforestation", "watershed", "environment"),
    "food_security": ("pangan", "beras", "pertanian", "petani", "panen", "irigasi", "food", "agriculture", "rice"),
    "economy": ("kemiskinan", "ekonomi", "umkm", "pengangguran", "pendapatan", "poverty", "economy", "unemployment"),
    "health": ("kesehatan", "stunting", "gizi", "penyakit", "sanitasi", "health", "malnutrition"),
    "education": ("pendidikan", "sekolah", "putus sekolah", "literasi", "education", "school"),
    "governance": ("tata kelola", "kebijakan", "regulasi", "perda", "anggaran", "governance", "policy"),
    "social_development": ("sosial", "masyarakat", "pedesaan", "rentan", "komunitas", "social", "rural", "community"),
}


@dataclass
class ContextResolutionResult:
    context: dict[str, Any] = field(default_factory=dict)
    clarification_needed: bool = False
    clarification_field: str | None = None
    clarification_question: str | None = None


class ContextResolverService:
    """Extracts geographic scope, domains, budget, and determines if 1 clarification is needed."""

    def resolve(
        self,
        message: str,
        existing_context: dict[str, Any],
        *,
        language: str = "id",
        require_region: bool = True,
        skip_clarification: bool = False,
    ) -> ContextResolutionResult:
        ctx = dict(existing_context)
        text = message.strip()
        lower = text.lower()

        # If user is answering a pending region clarification directly
        if ctx.get("pending_clarification") == "region" and len(text) >= 2:
            ctx["regency"] = text.strip().rstrip(".?!")
            ctx.pop("pending_clarification", None)
        else:
            # Extract Indonesian/general region patterns (Kabupaten X, Kota X, Provinsi X, di X)
            region_match = re.search(
                r"\b((?:Kabupaten|Kota|Provinsi|Kecamatan|Desa)\s+[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)",
                text,
            )
            if region_match:
                matched = region_match.group(1).strip()
                if matched.lower().startswith("provinsi"):
                    ctx["province"] = matched
                else:
                    ctx["regency"] = matched
            elif not ctx.get("regency") and not ctx.get("province"):
                # Check common fallback pattern "di <Region>"
                di_match = re.search(r"\bdi\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)", text)
                if di_match:
                    candidate = di_match.group(1).strip()
                    if candidate.lower() not in {"indonesia", "wilayah", "daerah"}:
                        ctx["regency"] = candidate

        if "country" not in ctx:
            ctx["country"] = "Indonesia"

        # Extract domains
        detected_domains = list(ctx.get("domains") or [])
        for domain, keywords in DOMAIN_KEYWORDS.items():
            if any(k in lower for k in keywords) and domain not in detected_domains:
                detected_domains.append(domain)
        if not detected_domains:
            detected_domains = ["governance"]
        ctx["domains"] = detected_domains

        # Extract numeric budget if mentioned (e.g. "anggaran 500 juta" or "budget 1000000")
        budget_match = re.search(r"(?:anggaran|budget|dana)\s*(?:rp\.?\s*)?(\d+(?:[.,]\d+)?)", lower)
        if budget_match:
            try:
                raw_num = float(budget_match.group(1).replace(",", "."))
                if "miliar" in lower or "billion" in lower:
                    raw_num *= 1_000_000_000
                elif "juta" in lower or "million" in lower:
                    raw_num *= 1_000_000
                ctx["budget"] = raw_num
            except ValueError:
                pass

        # Preserve main problem statement
        if not ctx.get("problem_statement") or len(text) > 25:
            if ctx.get("problem_statement") and ctx.get("regency") and text == ctx.get("regency"):
                pass
            else:
                ctx["problem_statement"] = text

        # Adaptive Clarification: ask at most 1 critical question if region is missing
        has_region = bool(ctx.get("regency") or ctx.get("province"))
        if require_region and not has_region and not skip_clarification:
            ctx["pending_clarification"] = "region"
            question = (
                "Saya siap membantu menganalisis persoalan tersebut. Wilayah mana yang menjadi fokus kajian "
                "(misalnya nama kabupaten/kota atau provinsi, atau ketik 'Nasional')?"
                if language == "id"
                else "I can help analyze this issue. Which specific region or province should the analysis focus on (e.g., Kabupaten Bandung, or 'National')?"
            )
            return ContextResolutionResult(
                context=ctx,
                clarification_needed=True,
                clarification_field="region",
                clarification_question=question,
            )

        ctx.pop("pending_clarification", None)
        return ContextResolutionResult(context=ctx, clarification_needed=False)
