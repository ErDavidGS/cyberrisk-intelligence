"""Local prioritization policy shared by the API and scientific engine."""

FORMULA = '50 × KEV + 25 × EPSS + 1.5 × CVSS + 2 × asset criticality'
PRIORITIES = ('critical', 'high', 'medium', 'low')


def contributions(kev: bool, epss: float | None, cvss: float | None, criticality: int):
    return {
        'KEV': 50 if kev else 0,
        'EPSS': 25 * epss if epss is not None else None,
        'CVSS': 1.5 * cvss if cvss is not None else None,
        'criticality': 2 * min(max(criticality, 1), 5),
    }


def evaluate(kev: bool, epss: float | None, cvss: float | None, criticality: int) -> tuple[float, str, str]:
    parts = contributions(kev, epss, cvss, criticality)
    score = round(max(0, min(100, sum(value for value in parts.values() if value is not None))), 2)
    priority = 'critical' if kev or score >= 80 else 'high' if score >= 55 else 'medium' if score >= 30 else 'low'
    reason = (
        f'KEV={"yes" if kev else "no"}; EPSS={"unavailable" if epss is None else f"{epss:.6f}"}; '
        f'CVSS={"unavailable" if cvss is None else cvss}; asset_criticality={criticality}. '
        'Score is a local policy, not a CISA/FIRST score.'
    )
    return score, priority, reason
