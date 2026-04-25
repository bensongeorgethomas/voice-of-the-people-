"""
Civic Intelligence Engine
=========================
Orchestrates the analysis of civic incidents using Gemini Pro Vision and
specialized authenticity detectors.
"""

import copy
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import vertexai
from vertexai.generative_models import (
    GenerativeModel,
    HarmBlockThreshold,
    HarmCategory,
    Part,
    SafetySetting,
)

from prompt_templates import AUTHENTICITY_PROMPT, IMAGE_ANALYSIS_PROMPT, VIDEO_ANALYSIS_PROMPT

logger = logging.getLogger(__name__)

_SAFETY_SETTINGS = [
    SafetySetting(category=HarmCategory.HARM_CATEGORY_HARASSMENT, threshold=HarmBlockThreshold.BLOCK_ONLY_HIGH),
    SafetySetting(category=HarmCategory.HARM_CATEGORY_HATE_SPEECH, threshold=HarmBlockThreshold.BLOCK_ONLY_HIGH),
    SafetySetting(category=HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT, threshold=HarmBlockThreshold.BLOCK_ONLY_HIGH),
    SafetySetting(category=HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT, threshold=HarmBlockThreshold.BLOCK_ONLY_HIGH),
]

_DEFAULT_REPORT: Dict[str, Any] = {
    "scene_description": "Analysis could not be completed.",
    "incident_type": "other",
    "severity": {"level": 0, "label": "Unknown", "justification": "Analysis failed."},
    "authenticity_assessment": {
        "is_ai_generated": False,
        "confidence": "low",
        "indicators": ["Analysis failed"],
        "recommendation": "manual_review",
    },
}

_CONFIDENCE_TEXT_TO_SCORE = {
    "low": 0.35,
    "medium": 0.65,
    "high": 0.9,
    "very_high": 0.95,
}

_RISK_PROBABILITY_TO_SCORE = {
    "low": 0.35,
    "medium": 0.6,
    "high": 0.8,
    "very_high": 0.92,
}


class CivicIntelligenceEngine:
    """Orchestrates structured civic incident reporting."""

    def __init__(
        self,
        project_id: str,
        location: str = "us-central1",
        model_name: str = "gemini-2.0-flash",
        **kwargs,  # Support legacy args like sightengine_user
    ):
        vertexai.init(project=project_id, location=location)
        self.model = GenerativeModel(model_name)
        self.model_name = model_name
        self.model_version = os.environ.get("GEMINI_MODEL_VERSION", model_name)
        self.pipeline_version = os.environ.get("VISION_PIPELINE_VERSION", "v1")
        self.prompt_version = os.environ.get("VISION_PROMPT_VERSION", "2026-02")
        self.location = location
        self.project_id = project_id
        logger.info("Engine initialized: project=%s, model=%s", project_id, model_name)

    def analyze_image(
        self,
        image_bytes: bytes,
        vision_labels: Optional[list[str]] = None,
        content_type: str = "image/jpeg",
    ) -> Dict[str, Any]:
        """Runs authenticity + civic analysis and appends governance metadata."""
        labels_str = ", ".join(vision_labels) if vision_labels else "none detected"
        prompt = IMAGE_ANALYSIS_PROMPT.replace("{vision_labels}", labels_str)

        # 1. Check with Sightengine first
        sightengine_valid = False
        sightengine_prob = 0.0
        USER = os.environ.get("SIGHTENGINE_USER")
        SECRET = os.environ.get("SIGHTENGINE_SECRET")
        if USER and SECRET:
            import requests
            try:
                response = requests.post(
                    "https://api.sightengine.com/1.0/check.json",
                    files={'media': ('image', image_bytes)},
                    data={'models': 'genai', 'api_user': USER, 'api_secret': SECRET},
                    timeout=30
                )
                if response.status_code == 200:
                    res = response.json()
                    if res.get('status') == 'success':
                        sightengine_prob = res.get('type', {}).get('ai_generated', 0.0)
                        sightengine_valid = True
                        logger.info("Sightengine GenAI score: %.2f%%", sightengine_prob * 100)
            except Exception as e:
                logger.error("Sightengine API error: %s", e)

        # 2. Call Gemini forensics as fallback/supplement
        forensic_raw = self._check_gemini_forensics(image_bytes, content_type)
        auth_report = self._normalize_authenticity_report(forensic_raw)
        
        # 3. Merge results (Sightengine takes priority if valid)
        if sightengine_valid:
            if sightengine_prob >= 0.5:
                auth_report["is_ai_generated"] = True
                auth_report["confidence"] = "high"
                auth_report["recommendation"] = "reject"
                auth_report.setdefault("indicators", []).insert(0, f"Sightengine scored as AI ({sightengine_prob:.1%})")
            else:
                auth_report["is_ai_generated"] = False
                auth_report["confidence"] = "high" if auth_report["confidence"] in ["low", "medium"] else auth_report["confidence"]
                auth_report["recommendation"] = "accept"
                auth_report.setdefault("indicators", []).insert(0, f"Sightengine scored as Real ({1.0 - sightengine_prob:.1%})")

        if auth_report.get("is_ai_generated") and auth_report.get("confidence") == "high":
            rejected = self._ai_rejection_report(auth_report)
            return self._enrich_report(rejected, media_type="image")

        image_part = Part.from_data(data=image_bytes, mime_type=content_type)
        report = self._generate(prompt, image_part)
        report["authenticity_assessment"] = auth_report
        return self._enrich_report(report, media_type="image")

    def analyze_video(
        self,
        video_bytes: bytes,
        content_type: str = "video/mp4",
        vision_labels: Optional[list[str]] = None,
    ) -> Dict[str, Any]:
        """Analyze video for civic incidents and append governance metadata."""
        labels_str = ", ".join(vision_labels) if vision_labels else "none detected"
        prompt = VIDEO_ANALYSIS_PROMPT.replace("{vision_labels}", labels_str)
        video_part = Part.from_data(data=video_bytes, mime_type=content_type)
        report = self._generate(prompt, video_part)
        if not isinstance(report.get("authenticity_assessment"), dict):
            report["authenticity_assessment"] = {
                "is_ai_generated": False,
                "confidence": "medium",
                "indicators": ["Video authenticity currently requires municipal review if uncertain."],
                "recommendation": "manual_review",
            }
        return self._enrich_report(report, media_type="video")

    def check_authenticity(self, image_bytes: bytes, content_type: str = "image/jpeg") -> Dict[str, Any]:
        """Backward compatible authenticity check."""
        raw = self._check_gemini_forensics(image_bytes, content_type)
        return self._normalize_authenticity_report(raw)

    def _check_gemini_forensics(self, image_bytes: bytes, content_type: str) -> Dict[str, Any]:
        """Internal forensic check using Gemini."""
        image_part = Part.from_data(data=image_bytes, mime_type=content_type)
        return self._generate(AUTHENTICITY_PROMPT, image_part)

    def _generate(self, prompt: str, media_part: Part) -> Dict[str, Any]:
        """Calls Gemini and parses JSON."""
        import json
        import re
        try:
            response = self.model.generate_content(
                [media_part, prompt],
                generation_config={"max_output_tokens": 4096, "temperature": 0.1},
                safety_settings=_SAFETY_SETTINGS,
            )

            text = response.text

            # Strip markdown code fences if Gemini wraps output
            # e.g.  ```json\n{...}\n```  or  ```\n{...}\n```
            clean = re.sub(r"```(?:json)?\s*", "", text).strip()

            # Find the outermost JSON object by tracking brace depth
            start = clean.find("{")
            if start != -1:
                depth = 0
                for i, ch in enumerate(clean[start:], start=start):
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            json_str = clean[start:i + 1]
                            try:
                                return json.loads(json_str)
                            except json.JSONDecodeError as json_err:
                                logger.error("JSON parse error after brace-balance extraction: %s", json_err)
                                break

            # Fallback: try parsing the whole cleaned text
            return json.loads(clean)

        except Exception as exc:
            logger.error("Generation failed: %s", exc)
            return copy.deepcopy(_DEFAULT_REPORT)

    def _normalize_authenticity_report(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize authenticity output into the civic schema."""
        if not isinstance(raw, dict):
            return copy.deepcopy(_DEFAULT_REPORT["authenticity_assessment"])

        if isinstance(raw.get("authenticity_assessment"), dict):
            auth = dict(raw["authenticity_assessment"])
            auth.setdefault("is_ai_generated", False)
            auth.setdefault("confidence", "low")
            auth.setdefault("indicators", ["No explicit forensic indicators provided."])
            auth.setdefault("recommendation", "manual_review")
            return auth

        image_type = str(raw.get("image_type", "unknown")).strip().lower()
        scores = raw.get("scores") if isinstance(raw.get("scores"), dict) else {}
        indicators = raw.get("indicators") if isinstance(raw.get("indicators"), list) else []
        indicators = [str(i) for i in indicators if str(i).strip()]

        score_values = []
        for key in (
            "texture_realism",
            "noise_grain",
            "lighting_physics",
            "edge_definition",
            "detail_consistency",
            "realism_check",
        ):
            val = self._safe_float(scores.get(key), default=0.0)
            if val > 0:
                score_values.append(max(1.0, min(5.0, val)))

        realism_score = sum(score_values) / len(score_values) if score_values else 3.0
        realism_probability = max(0.0, min(1.0, (realism_score - 1.0) / 4.0))

        if image_type == "photograph":
            verdict_probability = realism_probability
            is_ai_generated = False
        else:
            verdict_probability = 1.0 - realism_probability
            is_ai_generated = image_type == "ai_generated"

        confidence = self._confidence_level_from_score(verdict_probability)

        if image_type == "photograph":
            recommendation = "accept" if verdict_probability >= 0.5 else "manual_review"
        elif image_type == "ai_generated":
            recommendation = "reject" if verdict_probability >= 0.5 else "manual_review"
        else:
            recommendation = "manual_review"

        if not indicators:
            indicators = ["Forensic model returned no explicit indicators."]

        return {
            "is_ai_generated": is_ai_generated,
            "confidence": confidence,
            "indicators": indicators,
            "recommendation": recommendation,
            "image_type": image_type,
        }

    def _enrich_report(self, report: Dict[str, Any], media_type: str) -> Dict[str, Any]:
        """Attach confidence and governance metadata to every prediction."""
        if not isinstance(report, dict):
            report = copy.deepcopy(_DEFAULT_REPORT)

        score, level = self._compute_analysis_confidence(report)
        report["analysis_confidence_score"] = round(score, 3)
        report["analysis_confidence_level"] = level
        report["model_metadata"] = self._build_model_metadata(media_type)
        return report

    def _compute_analysis_confidence(self, report: Dict[str, Any]) -> tuple[float, str]:
        components: list[tuple[float, float]] = []

        root = report.get("root_cause_analysis")
        if isinstance(root, dict):
            root_conf = str(root.get("confidence", "")).strip().lower()
            if root_conf in _CONFIDENCE_TEXT_TO_SCORE:
                components.append((0.35, _CONFIDENCE_TEXT_TO_SCORE[root_conf]))

        risks = report.get("predictive_risks")
        if isinstance(risks, list) and risks:
            risk_scores = []
            for risk in risks:
                if not isinstance(risk, dict):
                    continue
                prob = str(risk.get("probability", "")).strip().lower()
                if prob in _RISK_PROBABILITY_TO_SCORE:
                    risk_scores.append(_RISK_PROBABILITY_TO_SCORE[prob])
            if risk_scores:
                components.append((0.2, sum(risk_scores) / len(risk_scores)))

        severity = report.get("severity")
        if isinstance(severity, dict):
            severity_level = self._safe_float(severity.get("level"), default=0.0)
            if severity_level > 0:
                components.append((0.25, max(0.1, min(1.0, severity_level / 10.0))))

        auth = report.get("authenticity_assessment")
        if isinstance(auth, dict):
            auth_conf = str(auth.get("confidence", "")).strip().lower()
            auth_score = _CONFIDENCE_TEXT_TO_SCORE.get(auth_conf)
            if auth_score is not None:
                if auth.get("is_ai_generated") and str(auth.get("recommendation", "")).lower() == "reject":
                    auth_score = min(auth_score, 0.25)
                components.append((0.2, auth_score))

        if components:
            weight_total = sum(weight for weight, _ in components)
            score = sum(weight * value for weight, value in components) / weight_total
        else:
            score = 0.4

        incident_type = str(report.get("incident_type", "")).strip().lower()
        if incident_type in {"other", "unknown"}:
            score -= 0.08

        actions = report.get("recommended_actions")
        if not isinstance(actions, list) or len(actions) == 0:
            score -= 0.05

        score = max(0.05, min(0.99, score))
        return score, self._confidence_level_from_score(score)

    def _build_model_metadata(self, media_type: str) -> Dict[str, Any]:
        return {
            "provider": "vertex_ai",
            "model_name": self.model_name,
            "model_version": self.model_version,
            "pipeline_version": self.pipeline_version,
            "prompt_version": self.prompt_version,
            "project_id": self.project_id,
            "location": self.location,
            "media_type": media_type,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    def _confidence_level_from_score(self, score: float) -> str:
        if score < 0.5:
            return "low"
        if score < 0.75:
            return "medium"
        return "high"

    def _safe_float(self, value: Any, default: float = 0.0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    def _ai_rejection_report(self, auth_data: Dict[str, Any]) -> Dict[str, Any]:
        """Standardized report for AI-detected content."""
        report = copy.deepcopy(_DEFAULT_REPORT)
        report.update(
            {
                "scene_description": "AI-generated content detected.",
                "incident_type": "ai_generated",
                "severity": {"level": 0, "label": "N/A", "justification": "Content is synthetic."},
                "authenticity_assessment": auth_data,
            }
        )
        return report
