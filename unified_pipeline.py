# -*- coding: utf-8 -*-
"""
Unified training-plan pipeline with LLM-only generation, robust JSON parsing/repair,
and integrated wellness content. Exports ResponseType for HTML formatters.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, cast

from context_agent import SimpleUserContext, context_agent
from llm_service import llm_service
from medical_screening import MedicalScreeningResult, medical_screener
from progression_validator import (
    progression_validator,
    ProgressionValidationResult,
)
from scientific_context_agent import (
    ScientificTrainingContext,
    scientific_context_agent,
)

logger = logging.getLogger(__name__)


# ============================================================================
# Public types this module exposes (referenced by formatters and callers)
# ============================================================================

class ResponseType(Enum):
    FULL_PLAN = "full_plan"
    REFERRAL_ONLY = "referral_only"
    MODIFIED_PLAN = "modified_plan"


@dataclass
class PlanConstraints:
    """Hard constraints computed for coaching context (simple string intensity)."""

    max_weekly_mileage: float
    max_weekly_increase_percent: float
    max_weekly_hard_sessions: int
    required_rest_days: int
    intensity_cap: str
    specific_modifications: List[str] = field(default_factory=list)


@dataclass
class WellnessContent:
    nutrition: Optional[str] = None
    strength_training: Optional[str] = None
    mindfulness: Optional[str] = None
    daily_coordination: Optional[Dict[str, Dict[str, str]]] = None


@dataclass
class GeneratedPlan:
    weeks: List[Dict[str, Any]]
    overall_guidance: str
    safety_notes: List[str]
    success_indicators: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "weeks": self.weeks,
            "overall_guidance": self.overall_guidance,
            "safety_notes": self.safety_notes,
            "success_indicators": self.success_indicators,
        }


@dataclass
class FinalResponse:
    response_type: ResponseType
    content: str
    medical_screening: MedicalScreeningResult
    constraints_applied: Optional[PlanConstraints]
    plan_data: Optional[GeneratedPlan]
    wellness_data: Optional[WellnessContent]
    validation_result: Optional[ProgressionValidationResult]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        def _safe(obj: Any) -> Any:
            if obj is None:
                return None
            try:
                return asdict(obj)
            except Exception:
                return obj.__dict__ if hasattr(obj, "__dict__") else obj

        return {
            "response_type": self.response_type.value,
            "content": self.content,
            "medical_screening": _safe(self.medical_screening),
            "constraints_applied": _safe(self.constraints_applied),
            "plan_data": self.plan_data.to_dict() if self.plan_data else None,
            "wellness_data": _safe(self.wellness_data),
            "validation_result": _safe(self.validation_result),
            "metadata": self.metadata,
        }


# ============================================================================
# Scientific LLM Plan Generator
# ============================================================================

class ScientificPlanGenerator:
    def __init__(self):
        self.model = getattr(llm_service, "model", None)

    # ------------------------- Public API -------------------------
    def generate_plan(self, context: ScientificTrainingContext) -> GeneratedPlan:
        if not self.model:
            raise RuntimeError("LLM model not available")

        weeks_count = max(1, int(getattr(context, "timeline_weeks", 8) or 8))
        prompt = self._build_scientific_prompt(context, weeks_count)

        response = self.model.generate_content(
            prompt,
            generation_config={"temperature": 0.2, "max_output_tokens": 12000},
        )

        resp_text = response.text if response and getattr(response, "text", None) else ""
        if not resp_text.strip():
            raise RuntimeError("LLM returned empty response for plan generation")

        try:
            plan_dict = self._parse_response(resp_text)
        except Exception as e:
            logger.warning(
                f"Primary plan JSON parse failed, attempting LLM repair: {e}"
            )
            repaired = self._attempt_json_repair(resp_text, weeks_count)
            if not repaired:
                raise RuntimeError("LLM returned invalid JSON and repair failed")
            plan_dict = repaired

        # Post-process: rounding and totals recompute
        plan_dict = self._force_round_all_distances(plan_dict)
        # Enforce long-run minima (7.0 HM, 5.0 generic)
        goal_key = (context.goal_type or "").lower()
        min_long = 7.0 if "half" in goal_key else 5.0
        plan_dict = self._enforce_long_run_minimum(plan_dict, min_long)
        plan_dict = self._recompute_week_totals(plan_dict)

        # Structural sanity: weeks count and ordering
        plan_dict = self._structural_sanity(plan_dict, weeks_count)

        # Build GeneratedPlan with concrete types
        weeks: List[Dict[str, Any]] = []
        weeks_raw: Any = plan_dict.get("weeks")
        if isinstance(weeks_raw, list):
            for w in weeks_raw:
                if isinstance(w, dict):
                    weeks.append(cast(Dict[str, Any], w))

        overall = str(
            plan_dict.get("overall_guidance", "Your personalized training plan.")
        )

        def _to_str_list(obj: Any) -> List[str]:
            out: List[str] = []
            if not isinstance(obj, list):
                return out
            for item in cast(List[Any], obj):
                try:
                    out.append(str(item))
                except Exception:
                    continue
            return out

        safety: List[str] = _to_str_list(plan_dict.get("safety_notes"))
        success: List[str] = _to_str_list(plan_dict.get("success_indicators"))

        return GeneratedPlan(
            weeks=weeks,
            overall_guidance=overall,
            safety_notes=safety,
            success_indicators=success,
        )

    # ------------------------- Prompt -------------------------
    def _build_scientific_prompt(self, context: ScientificTrainingContext, weeks_count: int) -> str:
        easy_note = "Builds mitochondrial density and capillarization; RPE 2–3; nasal-breathing check."
        long_note = "Extends aerobic endurance and glycogen economy; RPE 3; small negative split."
        tempo_note = "Raises lactate threshold; sustained moderate discomfort; talk in short phrases."
        intervals_note = "VO2max stimulus with full recoveries; crisp mechanics; avoid form breakdown."
        hills_note = "Neuromuscular strength and elastic return; drive knees/hips; tall posture."
        fartlek_note = "Varied pace for fun and stimulus; relaxed surges; controlled recoveries."
        rest_note = "Adaptation happens in recovery; light mobility or walk optional."

        lines: List[str] = []
        lines.append(
            f"Generate a {weeks_count}-week running plan. Return ONLY strict JSON (no code fences)."
        )
        lines.append("")
        lines.append("OUTPUT JSON SHAPE (STRICT)")
        lines.append("{")
        lines.append("  \"weeks\": [ { \"week_number\": 1, \"total_mileage\": 0, \"focus\": \"\", \"workouts\": [")
        lines.append(
            "    {\"day\": \"Monday\", \"type\": \"\", \"intensity\": \"\", \"distance\": 0, \"structure\": \"\", \"notes\": \"\"}"
        )
        lines.append("  ] } ],")
        lines.append("  \"overall_guidance\": \"\", \"safety_notes\": [], \"success_indicators\": []")
        lines.append("}")
        lines.append("")
        lines.append("RULES")
        lines.append(f"- Exactly {weeks_count} weeks: week_number 1..{weeks_count}.")
        lines.append("- Each week has exactly 7 workouts in Monday..Sunday order.")
        lines.append("- Keys and strings use double quotes. No comments. No trailing commas.")
        lines.append("- No raw line breaks inside string values; use \\n instead.")
        lines.append("- day ∈ {Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday}")
        lines.append(
            "- type ∈ {easy, long, tempo, interval, hills, fartlek, recovery, rest}; intensity ∈ {rest, easy, moderate, tempo, interval, hard}"
        )
        lines.append(
            "- Long runs ≥ 5.0 miles (≥ 7.0 if the goal is a half marathon). Round distances sensibly (0.5 mi)."
        )
        lines.append(
            '- Keep "structure" concise (≤200 chars). Make "notes" richer (mechanism, outcome, pacing cue, short citation).'
        )
        lines.append("")
        lines.append('PHYSIOLOGICAL NOTES (use within "notes")')
        for k, v in [
            ("Easy", easy_note),
            ("Long", long_note),
            ("Tempo", tempo_note),
            ("Intervals", intervals_note),
            ("Hills", hills_note),
            ("Fartlek", fartlek_note),
            ("Rest", rest_note),
        ]:
            lines.append(f"- {k}: {v}")
        lines.append("")
        lines.append("Return ONLY the JSON.")
        return "\n".join(lines)

    # ------------------------- Parse/repair helpers -------------------------
    def _parse_response(self, text: str) -> Dict[str, Any]:
        def strip_code_fences(s: str) -> str:
            s = s.strip()
            if "```json" in s:
                try:
                    s = s.split("```json", 1)[1].split("```", 1)[0]
                except Exception:
                    pass
            elif "```" in s:
                try:
                    s = s.split("```", 1)[1].split("```", 1)[0]
                except Exception:
                    pass
            return s.strip()

        def extract_first_json_object(s: str) -> str:
            start = s.find("{")
            if start == -1:
                return s
            depth = 0
            in_str = False
            esc = False
            end = None
            for i, ch in enumerate(s[start:], start):
                if in_str:
                    if esc:
                        esc = False
                    elif ch == "\\":
                        esc = True
                    elif ch == '"':
                        in_str = False
                else:
                    if ch == '"':
                        in_str = True
                    elif ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            end = i + 1
                            break
            if end:
                return s[start:end]
            return s[start:]

        def remove_comments_and_trailing_commas(s: str) -> str:
            s = re.sub(r"//.*?$", "", s, flags=re.MULTILINE)
            s = re.sub(r"/\*.*?\*/", "", s, flags=re.DOTALL)
            s = re.sub(r",\s*([}\]])", r"\1", s)
            return s

        def replace_non_json_literals(s: str) -> str:
            s = re.sub(r"\bNaN\b", "null", s)
            s = re.sub(r"\bInfinity\b", "null", s)
            s = re.sub(r"-Infinity", "null", s)
            s = re.sub(r"\bNone\b", "null", s)
            return s

        def normalize_quotes(s: str) -> str:
            s = s.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'")
            s = s.replace("“", '"').replace("”", '"').replace("’", "'")
            return s

        def escape_newlines_inside_strings(s: str) -> str:
            out: List[str] = []
            in_str = False
            esc = False
            for ch in s:
                if in_str:
                    if esc:
                        out.append(ch)
                        esc = False
                    else:
                        if ch == "\\":
                            out.append(ch)
                            esc = True
                            continue
                        if ch == '"':
                            in_str = False
                            out.append(ch)
                            continue
                        if ch in ("\n", "\r"):
                            out.append("\\n")
                            continue
                        out.append(ch)
                else:
                    out.append(ch)
                    if ch == '"':
                        in_str = True
            return "".join(out)

        def quote_unquoted_keys(s: str) -> str:
            out: List[str] = []
            in_str = False
            esc = False
            i = 0
            n = len(s)
            while i < n:
                ch = s[i]
                if in_str:
                    out.append(ch)
                    if esc:
                        esc = False
                    else:
                        if ch == "\\":
                            esc = True
                        elif ch == '"':
                            in_str = False
                    i += 1
                    continue
                if ch == '"':
                    in_str = True
                    out.append(ch)
                    i += 1
                    continue
                if ch in "{,":
                    out.append(ch)
                    i += 1
                    ws_start = i
                    while i < n and s[i] in (" ", "\t", "\r", "\n"):
                        i += 1
                    out.extend(list(s[ws_start:i]))
                    if i < n and s[i] not in ('"', '}', ']'):
                        start = i
                        while i < n and (s[i].isalnum() or s[i] in ("_", "-")):
                            i += 1
                        token = s[start:i]
                        j = i
                        while j < n and s[j] in (" ", "\t", "\r", "\n"):
                            j += 1
                        if token and j < n and s[j] == ":":
                            out.append('"' + token + '"')
                            out.extend(list(s[i:j]))
                            out.append(":")
                            i = j + 1
                            continue
                        else:
                            out.extend(list(token))
                            continue
                    else:
                        continue
                out.append(ch)
                i += 1
            return "".join(out)

        def escape_unescaped_quotes_inside_strings(s: str) -> str:
            out: List[str] = []
            in_str = False
            esc = False
            i = 0
            n = len(s)
            while i < n:
                ch = s[i]
                if in_str:
                    if esc:
                        out.append(ch)
                        esc = False
                    else:
                        if ch == "\\":
                            out.append(ch)
                            esc = True
                        elif ch == '"':
                            j = i + 1
                            while j < n and s[j] in (" ", "\t", "\r", "\n"):
                                j += 1
                            if j >= n or s[j] in (",", ":", "}", "]", "\n", "\r"):
                                out.append(ch)
                                in_str = False
                            else:
                                out.append("\\\"")
                        else:
                            out.append(ch)
                else:
                    out.append(ch)
                    if ch == '"':
                        in_str = True
                i += 1
            return "".join(out)

        raw = strip_code_fences(text)
        candidate = extract_first_json_object(raw)
        candidate = normalize_quotes(candidate)
        candidate = replace_non_json_literals(candidate)
        candidate = remove_comments_and_trailing_commas(candidate)
        candidate = escape_newlines_inside_strings(candidate)
        candidate = candidate.strip()
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as e1:
            logger.warning(
                f"Primary JSON parse failed, retrying cleanup: {e1}"
            )
            cleaned = candidate.replace("`", "")
            cleaned = escape_newlines_inside_strings(cleaned)
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError as e2:
                logger.warning(
                    f"Secondary parse failed, quoting keys: {e2}"
                )
                keyfixed = quote_unquoted_keys(cleaned)
                try:
                    return json.loads(keyfixed)
                except json.JSONDecodeError as e3:
                    logger.warning(
                        f"Key-quoting failed, escaping inner quotes: {e3}"
                    )
                    final = escape_unescaped_quotes_inside_strings(keyfixed)
                    return json.loads(final)

    def _attempt_json_repair(self, original_text: str, weeks_count: int) -> Optional[Dict[str, Any]]:
        if not self.model:
            return None
        shape = (
            '{\n'
            '  "weeks": [ { "week_number": 1, "total_mileage": 0, "focus": "", "workouts": [\n'
            '    {"day":"Monday","type":"","intensity":"","distance":0,"structure":"","notes":""}\n'
            '  ] } ],\n'
            '  "overall_guidance": "", "safety_notes": [], "success_indicators": []\n'
            '}\n'
        )
        repair_prompt = (
            "Reformat the following into STRICT JSON ONLY matching the schema: no comments, no trailing commas, "
            "double quotes for all keys/strings, and no markdown fences. Keep content; just fix formatting.\n\n"
            f"RULES: exactly {weeks_count} weeks with 7 workouts each (Mon..Sun); total_mileage equals sum of 7 distances; "
            "no raw newlines in strings. Long runs ≥ 5.0 miles (≥ 7.0 if HM).\n\n"
            f"SCHEMA (EXAMPLE):\n{shape}\n\nMALFORMED INPUT:\n{original_text}\n\nReturn ONLY the fixed JSON."
        )
        try:
            response = self.model.generate_content(
                repair_prompt,
                generation_config={"temperature": 0.0, "max_output_tokens": 12000},
            )
            fixed = response.text if response and getattr(response, "text", None) else ""
            if not fixed.strip():
                return None
            fixed = fixed.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'")
            fixed = fixed.replace("“", '"').replace("”", '"').replace("’", "'")
            # Escape raw newlines inside strings before parsing
            def _escape_nl(s: str) -> str:
                out: List[str] = []
                in_str = False
                esc = False
                for ch in s:
                    if in_str:
                        if esc:
                            out.append(ch)
                            esc = False
                        else:
                            if ch == "\\":
                                out.append(ch)
                                esc = True
                                continue
                            if ch == '"':
                                in_str = False
                                out.append(ch)
                                continue
                            if ch in ("\n", "\r"):
                                out.append("\\n")
                                continue
                            out.append(ch)
                    else:
                        out.append(ch)
                        if ch == '"':
                            in_str = True
                return "".join(out)

            fixed = _escape_nl(fixed)
            return self._parse_response(fixed)
        except Exception as e:
            logger.error(f"LLM JSON repair failed: {e}")
            return None

    # ------------------------- Utilities -------------------------
    def _round_to_sensible_distance(self, miles: float) -> float:
        if miles <= 0:
            return 0.0
        if miles >= 6.0:
            return round(miles * 2) / 2.0
        if miles < 3.5:
            return round(miles * 2) / 2.0
        return float(round(miles))

    def _force_round_all_distances(self, plan_dict: Dict[str, Any]) -> Dict[str, Any]:
        weeks_any: Any = plan_dict.get("weeks", [])
        weeks: List[Dict[str, Any]] = []
        if isinstance(weeks_any, list):
            for w in weeks_any:
                if isinstance(w, dict):
                    weeks.append(cast(Dict[str, Any], w))
        for week in weeks:
            workouts_raw: Any = week.get("workouts")
            workouts: List[Dict[str, Any]] = []
            if isinstance(workouts_raw, list):
                for wo in workouts_raw:
                    if isinstance(wo, dict):
                        workouts.append(cast(Dict[str, Any], wo))
            for workout in workouts:
                wtype = str(workout.get("type", "")).lower()
                dist = workout.get("distance", 0)
                try:
                    dist_val = float(dist)
                except (TypeError, ValueError):
                    dist_val = 0.0
                if wtype == "rest" or dist_val <= 0:
                    workout["distance"] = 0
                    continue
                if wtype == "long":
                    dist_val = max(5.0, dist_val)
                workout["distance"] = self._round_to_sensible_distance(dist_val)
        return plan_dict

    def _recompute_week_totals(self, plan_dict: Dict[str, Any]) -> Dict[str, Any]:
        weeks_raw: Any = plan_dict.get("weeks", [])
        weeks: List[Dict[str, Any]] = []
        if isinstance(weeks_raw, list):
            for w in weeks_raw:
                if isinstance(w, dict):
                    weeks.append(cast(Dict[str, Any], w))
        for week in weeks:
            total = 0.0
            workouts_raw: Any = week.get("workouts")
            workouts: List[Dict[str, Any]] = []
            if isinstance(workouts_raw, list):
                for wo in workouts_raw:
                    if isinstance(wo, dict):
                        workouts.append(cast(Dict[str, Any], wo))
            for w in workouts:
                try:
                    d = float(w.get("distance", 0) or 0)
                except Exception:
                    d = 0.0
                total += max(0.0, d)
            week["total_mileage"] = round(total, 1)
        return plan_dict

    def _enforce_long_run_minimum(self, plan_dict: Dict[str, Any], minimum: float) -> Dict[str, Any]:
        weeks_raw: Any = plan_dict.get("weeks", [])
        weeks: List[Dict[str, Any]] = []
        if isinstance(weeks_raw, list):
            for w in weeks_raw:
                if isinstance(w, dict):
                    weeks.append(cast(Dict[str, Any], w))
        for week in weeks:
            workouts_raw: Any = week.get("workouts")
            workouts: List[Dict[str, Any]] = []
            if isinstance(workouts_raw, list):
                for wo in workouts_raw:
                    if isinstance(wo, dict):
                        workouts.append(cast(Dict[str, Any], wo))
            for workout in workouts:
                if str(workout.get("type", "")).lower() == "long":
                    try:
                        d = float(workout.get("distance", 0) or 0)
                    except Exception:
                        d = 0.0
                    if d < minimum:
                        workout["distance"] = self._round_to_sensible_distance(minimum)
        return plan_dict

    def _structural_sanity(self, plan_dict: Dict[str, Any], weeks_count: int) -> Dict[str, Any]:
        weeks_raw: Any = plan_dict.get("weeks", [])
        weeks: List[Dict[str, Any]] = []
        if isinstance(weeks_raw, list):
            for w in weeks_raw:
                if isinstance(w, dict):
                    weeks.append(cast(Dict[str, Any], w))
        # Trim or pad weeks to requested count
        if len(weeks) > weeks_count:
            weeks = weeks[:weeks_count]
        elif len(weeks) < weeks_count:
            while len(weeks) < weeks_count:
                weeks.append(
                    {
                        "week_number": len(weeks) + 1,
                        "total_mileage": 0,
                        "focus": "Training",
                        "workouts": [
                            {
                                "day": d,
                                "type": "rest",
                                "intensity": "rest",
                                "distance": 0,
                                "structure": "",
                                "notes": "",
                            }
                            for d in [
                                "Monday",
                                "Tuesday",
                                "Wednesday",
                                "Thursday",
                                "Friday",
                                "Saturday",
                                "Sunday",
                            ]
                        ],
                    }
                )
        # Ensure day order and 7 items
        def _enforce_week(week: Dict[str, Any]) -> Dict[str, Any]:
            desired = [
                "Monday",
                "Tuesday",
                "Wednesday",
                "Thursday",
                "Friday",
                "Saturday",
                "Sunday",
            ]
            wos = week.get("workouts", []) or []
            by_day = {str(w.get("day", "")): w for w in wos if isinstance(w, dict)}
            new_wos = []
            for d in desired:
                w = by_day.get(d) or {
                    "day": d,
                    "type": "rest",
                    "intensity": "rest",
                    "distance": 0,
                    "structure": "",
                    "notes": "",
                }
                new_wos.append(w)
            week["workouts"] = new_wos
            return week

        enforced: List[Dict[str, Any]] = []
        for w in weeks:
            enforced.append(_enforce_week(cast(Dict[str, Any], w)))
        plan_dict["weeks"] = enforced
        return plan_dict


# ============================================================================
# Constraint Calculator
# ============================================================================

class ConstraintCalculator:
    def calculate_constraints(
        self, context: SimpleUserContext, screening: MedicalScreeningResult
    ) -> PlanConstraints:
        if context.current_weekly_mileage == 0:
            fitness = "beginner"
        elif context.current_weekly_mileage < 10:
            fitness = "beginner"
        elif context.current_weekly_mileage < 25:
            fitness = "intermediate"
        else:
            fitness = "advanced"

        constraints_map = {
            "beginner": {
                "max_mileage": 25,
                "max_increase": 10,
                "max_hard": 1,
                "rest_days": 2,
                "intensity": "moderate",
            },
            "intermediate": {
                "max_mileage": 45,
                "max_increase": 10,
                "max_hard": 2,
                "rest_days": 1,
                "intensity": "hard",
            },
            "advanced": {
                "max_mileage": 70,
                "max_increase": 10,
                "max_hard": 3,
                "rest_days": 1,
                "intensity": "very_hard",
            },
        }
        base = constraints_map[fitness]

        if context.age > 50:
            base["max_increase"] = 5
            base["rest_days"] += 1
        if context.age > 65:
            base["max_mileage"] *= 0.7
            base["max_hard"] = max(1, base["max_hard"] - 1)
        if context.bmi > 30:
            base["max_mileage"] *= 0.7
            base["max_hard"] = max(1, base["max_hard"] - 1)
            base["rest_days"] += 1

        modifications = list(screening.specific_recommendations)
        if screening.risk_level == "high":
            base["max_mileage"] *= 0.6
            base["max_hard"] = 1
            base["intensity"] = "moderate"
            base["rest_days"] += 1
        elif screening.risk_level == "moderate":
            base["max_mileage"] *= 0.8
            base["max_hard"] = max(1, base["max_hard"] - 1)

        return PlanConstraints(
            max_weekly_mileage=round(base["max_mileage"], 1),
            max_weekly_increase_percent=base["max_increase"],
            max_weekly_hard_sessions=base["max_hard"],
            required_rest_days=base["rest_days"],
            intensity_cap=base["intensity"],
            specific_modifications=modifications,
        )


# ============================================================================
# Wellness Generator (LLM)
# ============================================================================

class WellnessGenerator:
    def __init__(self):
        self.model = getattr(llm_service, "model", None)

    def _parse_llm_json(self, text: str) -> Dict[str, Any]:
        """Lightweight JSON cleaner for wellness outputs."""
        s = text.strip()
        if "```json" in s:
            try:
                s = s.split("```json", 1)[1].split("```", 1)[0]
            except Exception:
                pass
        elif "```" in s:
            try:
                s = s.split("```", 1)[1].split("```", 1)[0]
            except Exception:
                pass
        s = s.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'")
        s = s.replace("“", '"').replace("”", '"').replace("’", "'")
        s = re.sub(r"//.*?$", "", s, flags=re.MULTILINE)
        s = re.sub(r"/\*.*?\*/", "", s, flags=re.DOTALL)
        # Extract first balanced object
        start = s.find("{")
        if start != -1:
            depth = 0
            in_str = False
            esc = False
            end = None
            for i, ch in enumerate(s[start:], start):
                if in_str:
                    if esc:
                        esc = False
                    elif ch == "\\":
                        esc = True
                    elif ch == '"':
                        in_str = False
                else:
                    if ch == '"':
                        in_str = True
                    elif ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            end = i + 1
                            break
            if end:
                s = s[start:end]
        s = re.sub(r",\s*([}\]])", r"\1", s)
        try:
            return json.loads(s)
        except Exception:
            s2 = s.replace("`", "")
            return json.loads(s2)

    def generate_wellness_content(
        self,
        context: SimpleUserContext,
        constraints: PlanConstraints,
        components: List[str],
        training_plan: Optional[GeneratedPlan] = None,
    ) -> WellnessContent:
        wellness = WellnessContent()
        if not self.model:
            return wellness

        try:
            plan_weeks = training_plan.weeks if (training_plan and training_plan.weeks) else []
            preview_weeks = plan_weeks[:2]
            preview_text = json.dumps({"weeks": preview_weeks}, ensure_ascii=False)

            want_nutrition = "nutrition" in components
            want_strength = "strength" in components
            want_mind = "mindfulness" in components

            prompt = f"""
You are a board-certified sports dietitian and strength coach collaborating with an endurance coach.
Given the following training plan excerpt (JSON) for the next 1–2 weeks, produce wellness guidance that is fully aligned with each day's workout type and intensity, grounded in current sports science.

TRAINING PLAN PREVIEW (READ-ONLY):
{preview_text}

OUTPUT: Return ONLY valid JSON with this shape (keys present only for requested components):
{{
  "overall_nutrition": string,
  "overall_strength": string,
  "overall_mindfulness": string,
  "daily_coordination": {{
    "Monday": {{"nutrition": string, "strength": string, "mindfulness": string}},
    "Tuesday": {{ ... }},
    "Sunday": {{ ... }}
  }}
}}

RULES
- Strict JSON only: double quotes, no comments, no trailing commas, no markdown fences.
- Daily items must reflect the day's planned workout (rest/easy/tempo/interval/hills/long/fartlek).
- Strength timing: LLM decides. Typical 2 days/week, prefer rest/easy days; avoid long or hard days and adjacencies to hard.
- Nutrition detail: pre/during/post guidance with grams/kg and hydration.
- Mindfulness detail: named practice, duration, and 1–3 actionable cues.
"""

            response = self.model.generate_content(
                prompt,
                generation_config={"temperature": 0.2, "max_output_tokens": 6000},
            )

            text = response.text if response and getattr(response, "text", None) else ""
            data = self._parse_llm_json(text) if text.strip() else {}

            if want_nutrition:
                wellness.nutrition = (data.get("overall_nutrition") or "").strip() or None
            if want_strength:
                wellness.strength_training = (data.get("overall_strength") or "").strip() or None
            if want_mind:
                wellness.mindfulness = (data.get("overall_mindfulness") or "").strip() or None

            dc = data.get("daily_coordination") or {}
            filtered_dc: Dict[str, Dict[str, str]] = {}
            for day, items in (dc.items() if isinstance(dc, dict) else []):
                out: Dict[str, str] = {}
                if want_nutrition and isinstance(items, dict) and "nutrition" in items:
                    out["nutrition"] = str(items["nutrition"])
                if want_strength and isinstance(items, dict) and "strength" in items:
                    out["strength"] = str(items["strength"])
                if want_mind and isinstance(items, dict) and "mindfulness" in items:
                    out["mindfulness"] = str(items["mindfulness"])
                if out:
                    filtered_dc[day] = out
            if filtered_dc:
                wellness.daily_coordination = filtered_dc
        except Exception as e:
            logger.error(f"Wellness generation failed: {e}")

        return wellness


# ============================================================================
# Response Assembler
# ============================================================================

class ResponseAssembler:
    def assemble_response(
        self,
        context: SimpleUserContext,
        screening: MedicalScreeningResult,
        constraints: Optional[PlanConstraints],
        plan: Optional[GeneratedPlan],
        wellness: Optional[WellnessContent],
        validation: Optional[ProgressionValidationResult],
    ) -> FinalResponse:

        if not screening.can_generate_plan:
            response_type = ResponseType.REFERRAL_ONLY
            content = f"# Medical Consultation Required\n\n{screening.reasoning}"
            plan_data = None
            wellness_data = None
        elif screening.clearance_required:
            response_type = ResponseType.MODIFIED_PLAN
            content = self._generate_modified_plan_content(
                context, screening, constraints, plan, wellness
            )
            plan_data = plan
            wellness_data = wellness
        else:
            response_type = ResponseType.FULL_PLAN
            content = self._generate_full_plan_content(
                context, constraints, plan, wellness, validation
            )
            plan_data = plan
            wellness_data = wellness

        return FinalResponse(
            response_type=response_type,
            content=content,
            medical_screening=screening,
            constraints_applied=constraints,
            plan_data=plan_data,
            wellness_data=wellness_data,
            validation_result=validation,
            metadata={
                "generated_at": datetime.now().isoformat(),
                "risk_level": screening.risk_level,
                "quality_score": validation.overall_quality_score if validation else None,
            },
        )

    def _generate_modified_plan_content(self, context, screening, constraints, plan, wellness) -> str:
        return f"# Modified Training Plan - Medical Clearance Required\n\n{plan.overall_guidance if plan else ''}"

    def _generate_full_plan_content(self, context, constraints, plan, wellness, validation) -> str:
        return f"# Your {context.timeline_weeks}-Week Training Plan\n\n{plan.overall_guidance if plan else ''}"


# ============================================================================
# Unified Pipeline
# ============================================================================

class UnifiedPipeline:
    """
    Scientific context-driven pipeline. Orchestrates context -> screening -> constraints -> plan -> validation -> wellness.
    """

    def __init__(self):
        self.constraint_calculator = ConstraintCalculator()
        self.plan_generator = ScientificPlanGenerator()
        self.wellness_generator = WellnessGenerator()
        self.response_assembler = ResponseAssembler()

    def process_request(self, form_data: dict) -> FinalResponse:
        """Main pipeline."""

        logger.info("=" * 80)
        logger.info("Starting Scientific Pipeline")
        logger.info("=" * 80)

        try:
            # Step 1: Extract basic context
            logger.info("Step 1: Extracting user context")
            simple_context = context_agent.extract_user_context(form_data)

            # Step 2: Medical screening
            logger.info("Step 2: Medical screening")
            screening = medical_screener.screen_user(form_data)

            if not screening.can_generate_plan:
                return self.response_assembler.assemble_response(
                    simple_context, screening, None, None, None, None
                )

            # Step 3: Calculate safety constraints
            logger.info("Step 3: Calculating constraints")
            constraints = self.constraint_calculator.calculate_constraints(
                simple_context, screening
            )

            # Step 4: Generate SCIENTIFIC context
            logger.info("Step 4: Generating scientific context")
            scientific_context = scientific_context_agent.generate_scientific_context(
                simple_context
            )
            logger.info(
                f"Scientific context: Max {scientific_context.max_weekly_mileage}mi, "
                f"{scientific_context.weekly_increase_percent}% increase"
            )

            # Step 5: Generate plan via LLM
            logger.info("Step 5: Generating plan (LLM)")
            plan_data = self.plan_generator.generate_plan(scientific_context)
            logger.info(f"Plan generated: {len(plan_data.weeks)} weeks")

            # Step 6: Validation (quality scoring)
            logger.info("Step 6: Quality scoring")
            validation_result = progression_validator.validate_weekly_progression(
                plan_data.weeks,
                fitness_level="beginner"
                if simple_context.current_weekly_mileage < 10
                else "intermediate",
            )
            logger.info(
                f"Quality score: {validation_result.overall_quality_score:.0f}/100"
            )

            # Step 7: Wellness content
            wellness = None
            if hasattr(simple_context, "selected_components") and simple_context.selected_components:
                logger.info(
                    f"Step 7: Generating wellness: {simple_context.selected_components}"
                )
                wellness = self.wellness_generator.generate_wellness_content(
                    simple_context,
                    constraints,
                    simple_context.selected_components,
                    plan_data,
                )

            # Step 8: Assemble response
            logger.info("Step 8: Assembling response")
            response = self.response_assembler.assemble_response(
                simple_context, screening, constraints, plan_data, wellness, validation_result
            )

            logger.info("=" * 80)
            logger.info(f"Pipeline completed: {response.response_type.value}")
            logger.info("=" * 80)

            return response

        except Exception as e:
            logger.error(f"Pipeline error: {e}", exc_info=True)
            return self._generate_error_response(str(e))

    def _generate_error_response(self, error: str) -> FinalResponse:
        err = (error or "").lower()
        is_llm_failure = any(
            phrase in err
            for phrase in [
                "llm failed",
                "llm returned",
                "invalid plan",
                "invalid json",
                "could not parse",
                "validation failed",
                "generation failed",
                "empty response",
                "model not available",
                "llm model not available",
            ]
        )

        if is_llm_failure:
            user_message = f"""# Unable to Generate Training Plan

The AI system was unable to generate a valid training plan at this time.

What happened:
The AI did not provide a complete, validated training plan that meets safety standards.

What you can do:
1. Try again – regenerate your plan
2. Check your inputs – ensure all form fields are filled correctly
3. Contact support – if the issue persists after 2-3 attempts

Error details: {error[:200]}
"""
        else:
            user_message = f"""# System Error

An unexpected error occurred while processing your request.

Error: {error}

Please try again. If the issue persists, contact support.
"""

        error_screening = MedicalScreeningResult(
            risk_level="critical",
            clearance_required=True,
            absolute_contraindications=["System error - plan generation failed"],
            relative_contraindications=[],
            risk_factors=[],
            specific_recommendations=[
                "Try regenerating the plan",
                "Contact support if issue persists",
            ],
            professional_referrals=["Technical Support"],
            can_generate_plan=False,
            reasoning="Plan generation failed - no valid plan available",
        )

        return FinalResponse(
            response_type=ResponseType.REFERRAL_ONLY,
            content=user_message,
            medical_screening=error_screening,
            constraints_applied=None,
            plan_data=None,
            wellness_data=None,
            validation_result=None,
            metadata={
                "error": error,
                "error_type": "llm_failure" if is_llm_failure else "system_error",
                "generated_at": datetime.now().isoformat(),
                "retry_recommended": True,
            },
        )


# Backward compatibility for DI container
class PlanGenerator(ScientificPlanGenerator):
    pass


# ============================================================================
# Global Instance & Entry Point
# ============================================================================

unified_pipeline = UnifiedPipeline()


def process_user_request(form_data: Dict[str, Any]) -> FinalResponse:
    """Main entry point"""
    return unified_pipeline.process_request(form_data)