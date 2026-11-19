"""Recognise method-specific H2 calculation requests that the catalogue can satisfy."""

import re
from decimal import Decimal, InvalidOperation
from typing import Literal

from edcraft_validator.domains.chemistry.calculation_cases import KSP_INPUTS
from edcraft_validator.domains.chemistry.chemistry_types import Difficulty
from edcraft_validator.domains.chemistry.formula import FormulaError, parse_formula
from edcraft_validator.domains.domain_contract import UnsupportedAuthoringRequest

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
_KSP = r"(?:k_?\s*sp|solubility[- ]product)"
_STOICHIOMETRY_SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉ₛₚ", "0123456789sp")
_NUMERICAL_SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻−⁺", "0123456789--+")
_KSP_VALUE = re.compile(
    rf"(?P<symbol>\b{_KSP}\b)(?:\s+value)?"
    r"(?:\s+(?:for|of)\s+[a-z][a-z0-9]*(?:\s+[a-z][a-z0-9]*){0,3}?)?"
    r"[\s$`]*"
    r"(?:(?:=|:|\b(?:is(?: equal to)?|of|as|equals?|given as|set to)\b)[\s$`]*"
    r"|(?=[+-]?(?:\d+\.\d|\.\d|\d+e)))"
    r"(?P<mantissa>[+-]?(?:\d+(?:\.\d+)?|\.\d+))"
    r"(?:\s*(?:e|(?:[×x*]|\\times)\s*10\s*\^?)\s*\{?\s*"
    r"(?P<exponent>[+-]?\d+)\s*\}?)?(?![\w:]|\.\d)"
)
_SALT_NAME = re.compile(
    r"\b(?:ammonium|barium|calcium|caesium|cesium|strontium|magnesium|"
    r"sodium|potassium|lead|silver|aluminium|aluminum|lithium|copper|"
    r"iron|zinc|nickel|chromium|manganese|cobalt)(?:\s*\([ivx]+\))?"
    r"\s+[a-z]+(?:ide|ate|ite)\b"
)
_FORMULA = re.compile(r"\b(?:[A-Z][a-z]?\d*|\([A-Za-z0-9]+\)\d*){2,}\b")


def calculation_skill_cases(skill_id: str) -> tuple[str, ...]:
    return _CALCULATION_SKILLS.get(skill_id, ())


def paired_calculation_case(context_id: str) -> bool:
    return context_id in (*REDUCTION_CASES["hard"], *PRECIPITATION_CASES)


def requested_calculation_cases(
    prompt: str, difficulty: Difficulty, skill_id: str | None
) -> tuple[str, ...]:
    """Select calculation cases that preserve the supplied method and inputs."""
    if skill_id is not None and skill_id not in _CALCULATION_SKILLS:
        return ()
    prompt = re.sub(
        r"\b(?:rather than|instead of|as opposed to|not just|not simply|"
        r"not (?:predict|calculate|combine|asking about))\b[^.!?;]*",
        " ",
        prompt.translate(_STOICHIOMETRY_SUBSCRIPTS),
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\bk\s*_\s*\{\s*sp\s*\}", "ksp", prompt.casefold())
    ksp_mentioned = re.search(rf"\b{_KSP}\b", text)
    numerical_text = text.translate(_NUMERICAL_SUPERSCRIPTS)
    conversion = skill_id == "10.2.b-1" or (
        skill_id is None
        and ksp_mentioned
        and (
            re.search(r"\b(?:molar solubility|solubility in pure water)\b", text)
            or (
                re.search(r"\bsolubility\b(?![- ]product)", text)
                and _KSP_VALUE.search(numerical_text)
            )
        )
    )
    precipitate_mentioned = re.search(r"\bprecipitat\w*\b", text)
    ionic_product = re.search(r"\b(?:ionic product|ion product)\b", text)
    species = (
        _precipitation_species(prompt)
        if skill_id == "10.2.a-1" or (skill_id is None and precipitate_mentioned)
        else set()
    )
    precipitation = skill_id == "10.2.a-1" or (
        skill_id is None
        and (
            (ksp_mentioned and (precipitate_mentioned or ionic_product))
            or (ionic_product and precipitate_mentioned)
            or (
                species and re.search(r"\b(?:predict|determine|decide|whether)\b", text)
            )
        )
    )
    specified_ksp: set[Decimal] = set()
    if conversion or precipitation:
        specified_ksp = _specified_ksp(numerical_text)
        if specified_ksp:
            text = _KSP_VALUE.sub(r"\g<symbol> ", numerical_text)
    if not precipitation:
        species = set()
    if species - {"calcium fluoride", "CaF2"}:
        raise UnsupportedAuthoringRequest(
            "No verified precipitation case uses the specified precipitate."
        )

    if re.search(
        r"\b(?:electrolysis|nernst|disproportionation|common[- ]ion|non[- ]?standard|"
        r"draw|titrate|titration|open[- ]ended|written explanation|"
        r"temperature dependence|equilibrium constant|no calculator)\b"
        r"|\b\d+(?:\.\d+)?\s*(?:v|mol)\b"
        r"|\b\d(?:\.\d+)?\s*(?:[×x]\s*10|e[−-]\d)",
        text,
    ):
        return _match_solubility_inputs((), specified_ksp, species)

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

    solubility_cases: tuple[str, ...] = ()
    if conversion and not precipitation:
        solubility_cases = _solubility_cases(text)
    elif (
        precipitation
        and not conversion
        and difficulty == "medium"
        and not re.search(
            r"\b(?:mixing volumes?|dilution|minimum|threshold concentration)\b", text
        )
    ):
        solubility_cases = PRECIPITATION_CASES
    return _match_solubility_inputs(solubility_cases, specified_ksp, species)


def _specified_ksp(text: str) -> set[Decimal]:
    try:
        return {
            Decimal(f"{match['mantissa']}E{match['exponent'] or '0'}")
            for match in _KSP_VALUE.finditer(text)
        }
    except InvalidOperation as error:
        raise UnsupportedAuthoringRequest(
            "The specified Ksp is outside the supported range."
        ) from error


def _precipitation_species(prompt: str) -> set[str]:
    species = set(_SALT_NAME.findall(prompt.casefold()))
    for token in _FORMULA.findall(prompt):
        if token == "KSP":
            continue
        try:
            if len(parse_formula(token)) >= 2:
                species.add(token)
        except FormulaError:
            continue
    return species


def _match_solubility_inputs(
    cases: tuple[str, ...], specified_ksp: set[Decimal], species: set[str]
) -> tuple[str, ...]:
    if specified_ksp:
        selected = tuple(
            case
            for case in cases
            if case in KSP_INPUTS and Decimal(KSP_INPUTS[case]) in specified_ksp
        )
        if {Decimal(KSP_INPUTS[case]) for case in selected} != specified_ksp:
            raise UnsupportedAuthoringRequest(
                "No verified case uses the specified Ksp."
            )
        return selected
    if species and not cases:
        raise UnsupportedAuthoringRequest(
            "No verified case preserves the specified precipitate and conditions."
        )
    return cases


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
    forward = bool(
        re.search(
            rf"\b{_FIND}\s+(?:the\s+)?(?:numerical\s+)?{_KSP}\b"
            rf"|(?:molar )?solubility to (?:the )?{_KSP}\b"
            r"|from (?:the |given )?(?:molar )?solubility\b",
            text,
        )
    )
    inverse = bool(
        re.search(
            rf"\b{_FIND}\s+(?:the\s+)?(?:molar )?solubility\b(?! product)"
            rf"|from (?:the |given )?{_KSP}\b",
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
