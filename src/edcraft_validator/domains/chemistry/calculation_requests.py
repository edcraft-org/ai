"""Recognise method-specific H2 calculation requests that the catalogue can satisfy."""

import re
from typing import Literal

from edcraft_validator.domains.chemistry.chemistry_types import Difficulty

CELL_CASES = ("calc-cell-cu-zn", "calc-cell-ag-cu")
PRECIPITATION_CASES = ("calc-precipitate-forms", "calc-precipitate-absent")
SOLUBILITY_CASES = (
    "calc-solubility-equal-ksp",
    "calc-solubility-equal-solubility",
    "calc-solubility-double-ksp",
    "calc-solubility-double-solubility",
)
DEFAULT_SOLUBILITY_CASES = (SOLUBILITY_CASES[0], SOLUBILITY_CASES[3])
REDUCTION_CASES = {
    difficulty: tuple(
        f"calc-reduction-{difficulty}-{target}" for target in ("step", "overall")
    )
    for difficulty in ("medium", "hard")
}
_CALCULATION_SKILLS = {
    "12.e-1": CELL_CASES,
    "12.i-2": REDUCTION_CASES["medium"] + REDUCTION_CASES["hard"],
    "10.2.a-1": PRECIPITATION_CASES,
    "10.2.b-1": SOLUBILITY_CASES,
}
_FIND = r"(?:calculate|calculating|compute|work out|find|determine|deduce|derive)"


def calculation_skill_cases(skill_id: str) -> tuple[str, ...]:
    return _CALCULATION_SKILLS.get(skill_id, ())


def paired_calculation_case(context_id: str) -> bool:
    return context_id in (*REDUCTION_CASES["hard"], *PRECIPITATION_CASES)


def requested_calculation_cases(
    prompt: str, difficulty: Difficulty, skill_id: str | None
) -> tuple[str, ...]:
    """Keep broad, numerically specified and out-of-scope requests on the old route."""
    if skill_id is not None and skill_id not in _CALCULATION_SKILLS:
        return ()
    text = prompt.casefold().translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789"))
    text = re.sub(
        r"\b(?:rather than|instead of|as opposed to|not just|not simply|"
        r"not (?:predict|calculate|combine|asking about))\b[^.!?;]*",
        " ",
        text,
    )
    if re.search(
        r"\b(?:electrolysis|nernst|disproportionation|common[- ]ion|non[- ]?standard|"
        r"draw|titrate|titration|open[- ]ended|written explanation|"
        r"temperature dependence|equilibrium constant|no calculator)\b"
        r"|\b\d+(?:\.\d+)?\s*(?:v|mol)\b"
        r"|\b\d(?:\.\d+)?\s*(?:[×x]\s*10|e[−-]\d)",
        text,
    ):
        return ()

    potentials = (
        r"\b(?:reduction|electrode|half[- ]cell) potentials?\b"
        r"|\b(?:half[- ]reactions?|redox couples?)\b|\be°"
    )
    weighted = skill_id == "12.i-2" or (
        skill_id is None
        and re.search(potentials, text)
        and re.search(
            r"\b(?:successive|consecutive|sequential|weighted|gibbs|free[- ]energy)\b",
            text,
        )
    )
    if weighted:
        cases = REDUCTION_CASES.get(difficulty, ())
        if not cases:
            return ()
        step = bool(
            re.search(
                rf"\b(?:unknown|missing|individual|{_FIND})\b[^.!?;]{{0,40}}\bstep\b",
                text,
            )
        )
        overall = bool(
            re.search(
                rf"\b(?:{_FIND}|unknown|missing|ask(?:s|ing)? for)\b[^.!?;]{{0,36}}"
                r"\b(?:overall|combined|net)\s+(?:reduction\s+)?(?:potential|voltage)\b",
                text,
            )
        )
        if step != overall:
            # An explicit single numerical output takes precedence over a
            # difficulty label. The harder paired choice adds a cathode decision.
            if not re.search(r"\b(?:cathode|galvanic|electrode comparison)\b", text):
                cases = REDUCTION_CASES["medium"]
            return (cases[0] if step else cases[1],)
        return cases

    if skill_id == "12.e-1" or (
        skill_id is None
        and re.search(
            r"\b(?:standard )?cell (?:potential|voltage|emf)\b|\be°\s*cell\b",
            text,
        )
        and re.search(rf"\b(?:{_FIND}|subtract)\b", text)
        and not re.search(r"\b(?:gibbs|free energy|hydrogen electrode)\b", text)
    ):
        if difficulty != "easy":
            return ()
        zinc = bool(re.search(r"\b(?:zinc|zn)\b", text))
        silver = bool(re.search(r"\b(?:silver|ag)\b", text))
        if re.search(
            r"\b(?:magnesium|mg|iron|fe|lead|pb|aluminium|aluminum|al|"
            r"nickel|ni|tin|sn|cobalt|co|manganese|mn|platinum|pt|gold|au)\b",
            text,
        ):
            return ()
        if silver and zinc:
            return ()
        if zinc:
            return CELL_CASES[:1]
        if silver:
            return CELL_CASES[1:]
        return CELL_CASES

    ksp = bool(re.search(r"\b(?:k_?\s*sp|solubility product)\b", text))
    conversion = skill_id == "10.2.b-1" or (
        skill_id is None
        and ksp
        and re.search(r"\b(?:molar solubility|solubility in pure water)\b", text)
    )
    precipitation = skill_id == "10.2.a-1" or (
        skill_id is None
        and ksp
        and re.search(r"\b(?:precipitat\w*|ionic product|ion product)\b", text)
    )
    if conversion and not precipitation:
        return _solubility_cases(text)
    if difficulty != "medium":
        return ()
    if (
        precipitation
        and not conversion
        and not re.search(
            r"\b(?:mixing volumes?|dilution|minimum|threshold concentration)\b", text
        )
    ):
        return PRECIPITATION_CASES
    return ()


def _solubility_cases(text: str) -> tuple[str, ...]:
    equal = bool(
        re.search(r"\b(?:1\s*:\s*1|equal numbers?|calcium sul[fp]ate|caso4)\b", text)
    )
    double = bool(
        re.search(
            r"\b(?:1\s*:\s*2|twice as many|unequal (?:ion )?coefficients|"
            r"non[- ]1[- ]to[- ]1|calcium fluoride|caf2)\b",
            text,
        )
    )
    ksp = r"(?:k_?\s*sp|solubility product)"
    forward = bool(
        re.search(
            rf"\b{_FIND}\s+(?:the\s+)?(?:numerical\s+)?{ksp}\b"
            rf"|(?:molar )?solubility to (?:the )?{ksp}\b"
            r"|from (?:the |given )?(?:molar )?solubility\b",
            text,
        )
    )
    inverse = bool(
        re.search(
            rf"\b{_FIND}\s+(?:the\s+)?(?:molar )?solubility\b(?! product)"
            rf"|from (?:the |given )?{ksp}\b",
            text,
        )
    )
    if re.search(
        r"\b(?:barium|strontium|magnesium|sodium|potassium|lead|silver)\b|"
        r"\b2\s*:\s*1\b|\bcalcium (?:chloride|carbonate|hydroxide|phosphate)\b",
        text,
    ):
        return ()
    if forward and not inverse:
        return _solubility_ratio_cases(0, equal, double)
    if inverse and not forward:
        return _solubility_ratio_cases(1, equal, double)
    if equal != double:
        return SOLUBILITY_CASES[:2] if equal else SOLUBILITY_CASES[2:]
    return DEFAULT_SOLUBILITY_CASES


def _solubility_ratio_cases(
    target: Literal[0, 1], equal: bool, double: bool
) -> tuple[str, ...]:
    if equal == double:
        return (SOLUBILITY_CASES[target], SOLUBILITY_CASES[2 + target])
    return (SOLUBILITY_CASES[target if equal else 2 + target],)
