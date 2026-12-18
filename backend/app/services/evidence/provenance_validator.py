"""Provenance and offset validation for evidence quotations and claim-evidence links."""


def validate_evidence_offsets(
    source_text: str,
    quote_text: str,
    start_offset: int,
    end_offset: int,
) -> bool:
    """Verify that evidence offsets are valid and match quote_text in source_text."""
    if not quote_text or start_offset < 0 or end_offset <= start_offset:
        return False
    if end_offset > len(source_text):
        return False
    return source_text[start_offset:end_offset] == quote_text
