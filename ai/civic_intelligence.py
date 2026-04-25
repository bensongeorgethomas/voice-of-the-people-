from __future__ import annotations
import difflib
import math
import re
import statistics
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Sequence, Tuple, TypedDict


class AnalysisResult(TypedDict):
    category: str
    department: str
    priority: str
    severity_score: float
    sentiment: str
    tags: List[str]
    summary: str
    is_spam: bool
    is_duplicate: bool
    hotspot_flag: bool


CATEGORY_KEYWORDS: Dict[str, Dict[str, int]] = {
    "Road & Infrastructure": {
        "pothole": 5,
        "road": 3,
        "asphalt": 2,
        "crack": 2,
        "broken road": 4,
        "sinkhole": 5,
        "collapsed road": 4,
    },
    "Street Lighting": {
        "street light": 5,
        "streetlight": 5,
        "lamp": 3,
        "pole": 2,
        "flickering": 2,
        "dark road": 3,
        "no light": 3,
    },
    "Sanitation": {
        "garbage": 5,
        "trash": 4,
        "waste": 4,
        "overflowing bin": 5,
        "dump": 3,
        "rubbish": 3,
        "stink": 2,
        "smell": 2,
    },
    "Drainage & Water": {
        "water leak": 5,
        "leak": 3,
        "drain": 4,
        "drainage": 4,
        "sewage": 5,
        "flood": 5,
        "pipe burst": 5,
        "overflow": 4,
    },
    "Public Safety": {
        "unsafe": 4,
        "hazard": 4,
        "danger": 4,
        "fire": 6,
        "accident": 6,
        "electric shock": 5,
        "exposed wire": 5,
        "collapse": 5,
    },
    "Traffic & Transport": {
        "traffic": 4,
        "signal": 4,
        "congestion": 4,
        "parking": 2,
        "junction": 3,
        "bus stop": 2,
    },
    "Horticulture": {
        "tree": 3,
        "branch": 3,
        "park": 2,
        "fallen tree": 5,
        "garden": 2,
        "grass": 1,
    },
}

DEPARTMENT_MAP: Dict[str, str] = {
    "Road & Infrastructure": "Public Works Dept",
    "Street Lighting": "Electricity Board",
    "Sanitation": "Health & Sanitation",
    "Drainage & Water": "Water Supply Board",
    "Public Safety": "City Police / Fire",
    "Traffic & Transport": "Traffic Cell",
    "Horticulture": "Parks Dept",
    "Others": "General Admin",
}

# SLA hours by priority
SLA_HOURS: Dict[str, int] = {
    "Critical": 4,
    "High": 24,
    "Medium": 72,
    "Low": 168,
}

# Estimated costs by category (in currency units)
ESTIMATED_COSTS: Dict[str, Dict[str, float]] = {
    "Road & Infrastructure": {"base": 5000, "per_severity": 500},
    "Street Lighting": {"base": 500, "per_severity": 100},
    "Sanitation": {"base": 800, "per_severity": 150},
    "Drainage & Water": {"base": 3000, "per_severity": 400},
    "Public Safety": {"base": 2000, "per_severity": 300},
    "Traffic & Transport": {"base": 1500, "per_severity": 200},
    "Horticulture": {"base": 600, "per_severity": 80},
    "Others": {"base": 1000, "per_severity": 100},
}

NEGATIVE_WORDS = {
    "bad",
    "worst",
    "danger",
    "dangerous",
    "unsafe",
    "urgent",
    "broken",
    "blocked",
    "overflow",
    "leak",
    "flood",
    "dirty",
    "smell",
    "stink",
    "accident",
    "injury",
}

POSITIVE_WORDS = {
    "good",
    "clean",
    "safe",
    "fixed",
    "resolved",
    "thanks",
    "thank",
}

SPAM_TERMS = {
    "buy now",
    "discount",
    "promo",
    "loan",
    "casino",
    "crypto",
    "free money",
    "click here",
}

CRITICAL_TERMS = {
    "fire",
    "explosion",
    "accident",
    "injury",
    "collapse",
    "electric shock",
    "exposed wire",
}

ACTIVE_STATUSES = {"Pending", "Assigned", "In Progress", "Verification Pending"}

CHATBOT_GREETING_TERMS = {
    "hi",
    "hello",
    "hey",
    "heya",
    "hola",
    "namaste",
    "good morning",
    "good afternoon",
    "good evening",
}

# Malayalam greetings (in Malayalam script)
CHATBOT_GREETING_TERMS_MALAYALAM = {
    "ഹായ്",
    "ഹലോ",
    "നമസ്കാരം",
    "സുപ്രഭാതം",
    "ശുഭ ദിവസം",
}

# Manglish greetings (romanized Malayalam)
CHATBOT_GREETING_TERMS_MANGLISH = {
    "hai",
    "helo",
    "namaskkaram",
    "namaskaram",
    "suprabhathom",
    "suprabhatham",
    "shubha divasam",
    "entha vishesham",
    "entha visesham",
}

CHATBOT_WELLBEING_TERMS = {
    "how are you",
    "how are you doing",
    "how is your day",
    "how s your day",
    "how is your day going",
}

# Malayalam wellbeing terms
CHATBOT_WELLBEING_TERMS_MALAYALAM = {
    "സുഖമാണോ",
    "എങ്ങനെയുണ്ട്",
    "എല്ലാം ശരിയാണോ",
}

# Manglish wellbeing terms
CHATBOT_WELLBEING_TERMS_MANGLISH = {
    "sukhamano",
    "enganeya",
    "enganeyund",
    "enganeyanee",
    "ellam sheriyano",
    "ellam sheriyanoo",
}

CHATBOT_ROLE_HELP_HINTS = {
    "admin": "You can ask for overview, risk score, user problems, free workers, or safety checks.",
    "municipaladmin": "You can ask for user problems, urgent problems, or free workers.",
    "municipal_admin": "You can ask for user problems, urgent problems, or free workers.",
    "fieldworker": "You can ask for safety checks or critical tasks.",
    "worker": "You can ask for safety checks or critical tasks.",
    "citizen": "You can ask for nearby municipal locations, free workers, or report status.",
}

# Malayalam help hints
CHATBOT_ROLE_HELP_HINTS_MALAYALAM = {
    "admin": "നിങ്ങൾക്ക് അവലോകനം, റിസ്ക് സ്കോർ, ഉപയോക്തൃ പ്രശ്നങ്ങൾ, സ്വതന്ത്ര തൊഴിലാളികൾ, അല്ലെങ്കിൽ സുരക്ഷാ പരിശോധനകൾ എന്നിവയെക്കുറിച്ച് ചോദിക്കാം.",
    "municipaladmin": "നിങ്ങൾക്ക് ഉപയോക്തൃ പ്രശ്നങ്ങൾ, അടിയന്തിര പ്രശ്നങ്ങൾ, സ്വതന്ത്ര തൊഴിലാളികൾ എന്നിവയെക്കുറിച്ച് ചോദിക്കാം.",
    "municipal_admin": "നിങ്ങൾക്ക് ഉപയോക്തൃ പ്രശ്നങ്ങൾ, അടിയന്തിര പ്രശ്നങ്ങൾ, സ്വതന്ത്ര തൊഴിലാളികൾ എന്നിവയെക്കുറിച്ച് ചോദിക്കാം.",
    "fieldworker": "നിങ്ങൾക്ക് സുരക്ഷാ പരിശോധനകൾ അല്ലെങ്കിൽ നിർണായക ജോലികൾ എന്നിവയെക്കുറിച്ച് ചോദിക്കാം.",
    "worker": "നിങ്ങൾക്ക് സുരക്ഷാ പരിശോധനകൾ അല്ലെങ്കിൽ നിർണായക ജോലികൾ എന്നിവയെക്കുറിച്ച് ചോദിക്കാം.",
    "citizen": "നിങ്ങൾക്ക് സമീപത്തെ മുനിസിപ്പൽ സ്ഥലങ്ങൾ, സ്വതന്ത്ര തൊഴിലാളികൾ, അല്ലെങ്കിൽ റിപ്പോർട്ട് സ്റ്റാറ്റസ് എന്നിവയെക്കുറിച്ച് ചോദിക്കാം.",
}

# Manglish help hints
CHATBOT_ROLE_HELP_HINTS_MANGLISH = {
    "admin": "Ningalkku overview, risk score, user problems, free workers, allenkilk safety checks enivaye kurich chodhikam.",
    "municipaladmin": "Ningalkku user problems, urgent problems, free workers enivaye kurich chodhikam.",
    "municipal_admin": "Ningalkku user problems, urgent problems, free workers enivaye kurich chodhikam.",
    "fieldworker": "Ningalkku safety checks allenkilk critical tasks enivaye kurich chodhikam.",
    "worker": "Ningalkku safety checks allenkilk critical tasks enivaye kurich chodhikam.",
    "citizen": "Ningalkku samipathey municipal locations, free workers, allenkilk report status enivaye kurich chodhikam.",
}

CHATBOT_GREETING_WORDS = {"hi", "hello", "hey", "heya", "hola", "namaste"}
CHATBOT_GREETING_FILLER_WORDS = {"there", "please", "team", "friend", "everyone"}

# Malayalam and Manglish greeting words
CHATBOT_GREETING_WORDS_MALAYALAM = {"ഹായ്", "ഹലോ", "നമസ്കാരം", "സുപ്രഭാതം"}
CHATBOT_GREETING_WORDS_MANGLISH = {"hai", "helo", "namaskkaram", "namaskaram", "suprabhathom"}
CHATBOT_GREETING_FILLER_WORDS_MANGLISH = {"entha", "enthu", "vishesham", "visesham"}


def _clean_text(text: str) -> str:
    lowered = text.lower()
    lowered = re.sub(r"http\S+|www\.\S+", " ", lowered)
    # Keep Malayalam characters along with English
    lowered = re.sub(r"[^a-z0-9\s\u0D00-\u0D7F]", " ", lowered)
    lowered = re.sub(r"\s+", " ", lowered).strip()
    return lowered


def _tokenize(clean_text: str) -> List[str]:
    return [token for token in clean_text.split(" ") if token]


def _count_phrase(clean_text: str, phrase: str) -> int:
    if " " in phrase:
        return 1 if phrase in clean_text else 0
    return len(re.findall(rf"\b{re.escape(phrase)}\b", clean_text))


def _clean_for_similarity(text: str) -> str:
    return re.sub(r"\s+", " ", _clean_text(text)).strip()


def clean_and_prepare_text(text: str) -> Tuple[str, List[str]]:
    clean_text = _clean_text(text)
    return clean_text, _tokenize(clean_text)


def _pick_chatbot_reply(seed_text: str, options: Sequence[str]) -> str:
    if not options:
        return ""
    index = sum(ord(ch) for ch in seed_text) % len(options)
    return options[index]


def _detect_language(text: str) -> str:
    """Detect if text is in Malayalam, Manglish, or English."""
    # Check for Malayalam script (Unicode range 0D00-0D7F)
    if re.search(r'[\u0D00-\u0D7F]', text):
        return "malayalam"
    
    # Check for common Manglish words
    clean = text.lower()
    manglish_indicators = {
        "entha", "enthu", "ningal", "ningalkku", "kurich", "chodhikam",
        "sukhamano", "enganeya", "enganeyund", "sheriyano", "namaskaram",
        "suprabhathom", "vishesham", "visesham", "ellam",
    }
    
    if any(word in clean for word in manglish_indicators):
        return "manglish"
    
    return "english"


def get_chatbot_smalltalk_reply(
    message: str,
    role: str = "Citizen",
    language_code: str = "en-IN",
    language_name: str = "English",
) -> Optional[str]:
    clean_text = _clean_text(message or "")
    if not clean_text:
        return "Please type a message so I can help."

    # If caller specifies language explicitly, honour it
    if language_code == "ml-IN":
        language = "malayalam"
    elif language_code == "hi-IN":
        language = "hindi"
    elif language_code not in ("en-IN", None, ""):
        language = "english"  # fallback for other Indian languages
    else:
        language = _detect_language(message or "")
    
    role_key = (role or "Citizen").strip().lower()
    
    # Select appropriate help hint based on language
    if language == "malayalam":
        help_hint = CHATBOT_ROLE_HELP_HINTS_MALAYALAM.get(
            role_key,
            CHATBOT_ROLE_HELP_HINTS_MALAYALAM["citizen"],
        )
    elif language == "manglish":
        help_hint = CHATBOT_ROLE_HELP_HINTS_MANGLISH.get(
            role_key,
            CHATBOT_ROLE_HELP_HINTS_MANGLISH["citizen"],
        )
    else:
        help_hint = CHATBOT_ROLE_HELP_HINTS.get(
            role_key,
            CHATBOT_ROLE_HELP_HINTS["citizen"],
        )

    tokens = _tokenize(clean_text)
    token_set = set(tokens)
    
    # Check for greetings in all languages
    greeting_detected = (
        clean_text in CHATBOT_GREETING_TERMS
        or clean_text in CHATBOT_GREETING_TERMS_MALAYALAM
        or clean_text in CHATBOT_GREETING_TERMS_MANGLISH
        or bool(token_set & {"hi", "hello", "hey", "hai", "helo"})
        or bool(token_set & CHATBOT_GREETING_WORDS_MALAYALAM)
        or bool(token_set & CHATBOT_GREETING_WORDS_MANGLISH)
        or any(clean_text.startswith(f"{term} ") for term in ("hi", "hello", "hey", "hai", "helo"))
    )
    
    if greeting_detected:
        all_greeting_words = CHATBOT_GREETING_WORDS | CHATBOT_GREETING_WORDS_MALAYALAM | CHATBOT_GREETING_WORDS_MANGLISH
        all_filler_words = CHATBOT_GREETING_FILLER_WORDS | CHATBOT_GREETING_FILLER_WORDS_MANGLISH
        
        non_greeting_tokens = [
            token
            for token in tokens
            if token not in all_greeting_words
            and token not in all_filler_words
            and token not in {"good", "morning", "afternoon", "evening"}
        ]
        if len(non_greeting_tokens) > 1:
            return None
        
        # Respond in detected language
        if language == "malayalam":
            greeting_replies = [
                "ഹായ്! ഇന്ന് ഞാൻ നിങ്ങളെ എങ്ങനെ സഹായിക്കാം?",
                "നമസ്കാരം! നിങ്ങളുടെ ദിവസം എങ്ങനെയാണ്?",
                "ഹലോ, സഹായിക്കാൻ സന്തോഷമുണ്ട്.",
            ]
        elif language == "manglish":
            greeting_replies = [
                "Hai! Innu njaan ningale engane sahayikam?",
                "Namaskaram! Ningalude divasam enganeyanu?",
                "Helo, sahayikan santhoshamundu.",
            ]
        else:
            greeting_replies = [
                "Hi! How can I help you today?",
                "Hello! How is your day going?",
                "Hey there, happy to help.",
            ]
        return f"{_pick_chatbot_reply(clean_text, greeting_replies)} {help_hint}"

    # Check for wellbeing questions in all languages
    wellbeing_detected = (
        any(term in clean_text for term in CHATBOT_WELLBEING_TERMS)
        or any(term in clean_text for term in CHATBOT_WELLBEING_TERMS_MALAYALAM)
        or any(term in clean_text for term in CHATBOT_WELLBEING_TERMS_MANGLISH)
    )
    
    if wellbeing_detected:
        # Respond in detected language
        if language == "malayalam":
            wellbeing_replies = [
                "ഞാൻ നന്നായിരിക്കുന്നു, സഹായിക്കാൻ തയ്യാറാണ്.",
                "നന്നായി. ചോദിച്ചതിന് നന്ദി.",
                "എല്ലാം ശരിയാണ്. ഞാൻ തയ്യാറാണ്.",
            ]
        elif language == "manglish":
            wellbeing_replies = [
                "Njaan nannaayirikkanu, sahayikan thayyaraanu.",
                "Nannaayi. Chodhichathinu nandhi.",
                "Ellam sheriyanu. Njaan thayyaraanu.",
            ]
        else:
            wellbeing_replies = [
                "I am doing well and ready to help.",
                "Doing great. Thanks for asking.",
                "All good here. I am ready when you are.",
            ]
        return f"{_pick_chatbot_reply(clean_text, wellbeing_replies)} {help_hint}"
    
    # Check for thank you in all languages
    thank_you_terms = {"thanks", "thank you", "thx", "നന്ദി", "nandhi", "thanks"}
    if any(term in clean_text for term in thank_you_terms):
        if language == "malayalam":
            return "സ്വാഗതം. മറ്റെന്തെങ്കിലും വേണമെങ്കിൽ എന്നെ അറിയിക്കുക."
        elif language == "manglish":
            return "Swagatham. Mattenthenkilum venamenkil enne ariyikku."
        else:
            return "You are welcome. Let me know if you need anything else."

    return None


def analyze_complaint(
    text: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    nearby_complaints_count: int = 0,
    existing_complaints: Optional[List[str]] = None,
) -> AnalysisResult:
    complaint_text = text
    clean_text, tokens = clean_and_prepare_text(complaint_text)
    
    category_scores: Dict[str, float] = {}
    for cat_name, keywords in CATEGORY_KEYWORDS.items():
        score = 0.0
        for phrase, weight in keywords.items():
            count = _count_phrase(clean_text, phrase)
            score += count * weight
        category_scores[cat_name] = score
    
    best_category = max(category_scores, key=category_scores.get) if category_scores else "Others"
    if category_scores[best_category] == 0:
        best_category = "Others"
    
    department = DEPARTMENT_MAP.get(best_category, "General Admin")
    
    neg_count = sum(1 for token in tokens if token in NEGATIVE_WORDS)
    pos_count = sum(1 for token in tokens if token in POSITIVE_WORDS)
    
    if neg_count > pos_count:
        sentiment = "Negative"
    elif pos_count > neg_count:
        sentiment = "Positive"
    else:
        sentiment = "Neutral"
    
    severity_score = min(10.0, category_scores[best_category] / 2.0 + neg_count * 0.5)
    
    critical_count = sum(1 for token in tokens if token in CRITICAL_TERMS)
    if critical_count > 0:
        severity_score = min(10.0, severity_score + critical_count * 2.0)
    
    if severity_score >= 8.0:
        priority = "Critical"
    elif severity_score >= 5.0:
        priority = "High"
    elif severity_score >= 2.5:
        priority = "Medium"
    else:
        priority = "Low"
    
    tags = []
    if critical_count > 0:
        tags.append("critical")
    if "urgent" in tokens:
        tags.append("urgent")
    if latitude is not None and longitude is not None:
        tags.append("geo_tagged")
    
    summary = complaint_text[:100] + "..." if len(complaint_text) > 100 else complaint_text
    
    is_spam = any(term in clean_text for term in SPAM_TERMS)
    is_duplicate = False
    hotspot_flag = severity_score >= 7.0
    
    return {
        "category": best_category,
        "department": department,
        "priority": priority,
        "severity_score": round(severity_score, 2),
        "sentiment": sentiment,
        "tags": tags,
        "summary": summary,
        "is_spam": is_spam,
        "is_duplicate": is_duplicate,
        "hotspot_flag": hotspot_flag,
    }


def recommend_action(complaint: Dict[str, Any]) -> str:
    priority = complaint.get("priority", "Low")
    category = complaint.get("category", "Others")
    
    if priority == "Critical":
        return f"URGENT: Immediately dispatch emergency team. Contact {DEPARTMENT_MAP.get(category, 'General Admin')} within 1 hour."
    elif priority == "High":
        return f"Assign to {DEPARTMENT_MAP.get(category, 'General Admin')} today. Site inspection required within 24 hours."
    elif priority == "Medium":
        return f"Schedule inspection by {DEPARTMENT_MAP.get(category, 'General Admin')} within 3 days."
    else:
        return f"Add to regular maintenance queue for {DEPARTMENT_MAP.get(category, 'General Admin')}."


def get_municipal_action_view(complaints_data: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    pending_critical = [c for c in complaints_data if isinstance(c, dict) and c.get("priority") == "Critical" and c.get("status") in ACTIVE_STATUSES]
    pending_high = [c for c in complaints_data if isinstance(c, dict) and c.get("priority") == "High" and c.get("status") in ACTIVE_STATUSES]
    
    return {
        "pending_critical_count": len(pending_critical),
        "pending_high_count": len(pending_high),
        "top_critical": pending_critical[:5],
        "top_high": pending_high[:5],
    }


def get_worker_tasks_summary(worker_id: int, assignments_data: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    tasks = [a for a in assignments_data if a.get("worker_id") == worker_id]
    active_tasks = [t for t in tasks if t.get("report_status") in ACTIVE_STATUSES]
    
    # Enrich tasks with flattened AI data
    enriched_tasks = []
    for task in active_tasks:
        # Clone to avoid mutating original
        task_view = task.copy()
        
        # Try to find analysis data in various possible fields
        ai_data = task.get("ai_analysis") or task.get("civic_intelligence") or {}
        
        # If it's a string (JSON), parse it
        if isinstance(ai_data, str):
            try:
                import json
                ai_data = json.loads(ai_data)
            except:
                ai_data = {}
        
        # Use the single-item formatter
        enriched = get_worker_task_view(ai_data, task)
        task_view.update(enriched)
        
        enriched_tasks.append(task_view)

    return {
        "worker_id": worker_id,
        "total_tasks": len(tasks),
        "active_tasks": len(active_tasks),
        "task_list": enriched_tasks,
    }


def get_worker_task_view(ai_data: Dict[str, Any], assignment: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Format a single task/report analysis for worker view.
    Matches the signature expected by main.py
    """
    task_view = {}
    
    # Extract Civic Analysis (Gemini)
    civic = ai_data.get("civic_analysis", {})
    
    # Map fields to top-level for frontend convenience
    task_view["scene_description"] = civic.get("scene_description")
    task_view["incident_type"] = civic.get("incident_type")
    task_view["environmental_context"] = civic.get("environmental_context")
    task_view["root_cause_analysis"] = civic.get("root_cause_analysis")
    task_view["predictive_risks"] = civic.get("predictive_risks")
    task_view["public_safety_impact"] = civic.get("public_safety_impact")
    task_view["recommended_actions"] = civic.get("recommended_actions")
    
    # Extract Labels/Tags (Vision API)
    # Could be in ai_data['labels'] or ai_data['tags']
    task_view["labels"] = ai_data.get("labels") or ai_data.get("tags") or []
    
    # Extract Safety Flag & Details
    task_view["safety_flag"] = ai_data.get("is_flagged", False)
    task_view["safe_search"] = ai_data.get("safe_search", {})
    
    return task_view


def get_citizen_feedback(report_id: int, complaints_data: Sequence[Dict[str, Any]]) -> Optional[str]:
    complaint = next((c for c in complaints_data if isinstance(c, dict) and c.get("report_id") == report_id), None)
    if not complaint:
        return None
    
    status = complaint.get("status", "Unknown")
    if status == "Resolved":
        return f"Your complaint (ID: {report_id}) has been resolved. Thank you for your patience!"
    elif status == "In Progress":
        return f"Your complaint (ID: {report_id}) is currently being worked on. Expected resolution soon."
    elif status == "Assigned":
        return f"Your complaint (ID: {report_id}) has been assigned to a field worker."
    else:
        return f"Your complaint (ID: {report_id}) is pending review."


def get_admin_insights(complaints_data: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    if not complaints_data:
        return {
            "hotspot_zones": [],
            "high_severity_clusters": [],
            "municipality_risk_score": 0.0,
            "average_resolution_time_hours": None,
            "spam_statistics": {"total": 0, "spam_count": 0, "spam_rate": 0.0},
            "worker_efficiency_indicators": {
                "average_resolution_time_hours": None,
                "backlog_by_worker": {},
                "closure_rate_by_worker": {},
            },
        }

    total = len(complaints_data)
    severities = [float(c.get("severity_score", 0.0)) for c in complaints_data if isinstance(c, dict)]
    avg_severity = statistics.mean(severities) if severities else 0.0
    hotspots = [c for c in complaints_data if isinstance(c, dict) and c.get("hotspot_flag")]
    high_severity = [c for c in complaints_data if isinstance(c, dict) and float(c.get("severity_score", 0)) >= 8.0]
    spam_count = sum(1 for c in complaints_data if isinstance(c, dict) and c.get("is_spam"))

    risk_score = (
        (avg_severity / 10.0) * 55
        + (len(high_severity) / total) * 30
        + (len(hotspots) / total) * 20
        - (spam_count / total) * 5
    )
    risk_score = round(max(0.0, min(100.0, risk_score)), 1)

    zone_bucket: Dict[str, Dict[str, Any]] = {}
    for item in complaints_data:
        zone = str(item.get("zone") or "Unknown")
        bucket = zone_bucket.setdefault(
            zone,
            {"zone": zone, "total_reports": 0, "hotspot_reports": 0, "high_severity_reports": 0},
        )
        bucket["total_reports"] += 1
        if item.get("hotspot_flag"):
            bucket["hotspot_reports"] += 1
        if float(item.get("severity_score", 0)) >= 8.0:
            bucket["high_severity_reports"] += 1

    hotspot_zones = sorted(
        [v for v in zone_bucket.values() if v["hotspot_reports"] > 0],
        key=lambda x: (x["hotspot_reports"], x["total_reports"]),
        reverse=True,
    )

    high_clusters = sorted(
        [v for v in zone_bucket.values() if v["high_severity_reports"] > 0],
        key=lambda x: (x["high_severity_reports"], x["total_reports"]),
        reverse=True,
    )

    resolution_times = [item.get("resolution_time_hours") for item in complaints_data]
    resolution_times = [float(v) for v in resolution_times if isinstance(v, (int, float))]
    avg_resolution_time = round(statistics.mean(resolution_times), 2) if resolution_times else None

    backlog_by_worker: Dict[str, int] = {}
    worker_total: Dict[str, int] = {}
    worker_closed: Dict[str, int] = {}
    for item in complaints_data:
        worker = item.get("worker_id")
        if worker is None:
            continue
        worker_key = str(worker)
        worker_total[worker_key] = worker_total.get(worker_key, 0) + 1
        if str(item.get("status")) == "Resolved":
            worker_closed[worker_key] = worker_closed.get(worker_key, 0) + 1
        else:
            backlog_by_worker[worker_key] = backlog_by_worker.get(worker_key, 0) + 1

    closure_rate_by_worker = {
        worker: round(worker_closed.get(worker, 0) / total_count, 3)
        for worker, total_count in worker_total.items()
        if total_count > 0
    }

    return {
        "hotspot_zones": hotspot_zones,
        "high_severity_clusters": high_clusters,
        "municipality_risk_score": risk_score,
        "average_resolution_time_hours": avg_resolution_time,
        "spam_statistics": {
            "total": total,
            "spam_count": spam_count,
            "spam_rate": round(spam_count / total, 3) if total > 0 else 0.0,
        },
        "worker_efficiency_indicators": {
            "average_resolution_time_hours": avg_resolution_time,
            "backlog_by_worker": backlog_by_worker,
            "closure_rate_by_worker": closure_rate_by_worker,
        },
    }


def get_available_workers(
    workers_data: Sequence[Dict[str, Any]],
    assignments_data: Sequence[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    active_by_worker: Dict[int, int] = {}
    for assignment in assignments_data:
        status = str(assignment.get("report_status") or "")
        if status not in ACTIVE_STATUSES:
            continue
        worker_id = assignment.get("worker_id")
        if isinstance(worker_id, int):
            active_by_worker[worker_id] = active_by_worker.get(worker_id, 0) + 1

    available: List[Dict[str, Any]] = []
    for worker in workers_data:
        worker_id = worker.get("id")
        if not isinstance(worker_id, int):
            continue
        active_tasks = active_by_worker.get(worker_id, 0)
        if active_tasks == 0:
            available.append(
                {
                    "id": worker_id,
                    "name": worker.get("name", "Unknown"),
                    "phone": worker.get("phone"),
                    "active_tasks": active_tasks,
                }
            )
    return available


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


def get_nearby_municipal_locations(
    latitude: Optional[float],
    longitude: Optional[float],
    municipal_locations: Sequence[Dict[str, Any]],
    limit: int = 5,
    only_municipalities: bool = False,
) -> List[Dict[str, Any]]:
    if latitude is None or longitude is None:
        return []
    rows: List[Dict[str, Any]] = []
    for location in municipal_locations:
        location_type = str(location.get("type", "Municipality")).strip()
        location_type_normalized = location_type.lower()
        location_name_normalized = str(location.get("name", "")).strip().lower()
        if only_municipalities:
            is_corporation = "corporation" in location_type_normalized or "corporation" in location_name_normalized
            is_municipality = (
                location_type_normalized == "municipality"
                or "municipality" in location_name_normalized
            )
            if is_corporation or not is_municipality:
                continue
        lat = location.get("lat")
        lon = location.get("lng", location.get("lon"))
        if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
            continue
        dist = _haversine_km(float(latitude), float(longitude), float(lat), float(lon))
        rows.append(
            {
                "name": location.get("name", "Municipal Office"),
                "type": location_type,
                "lat": float(lat),
                "lng": float(lon),
                "distance_km": round(dist, 2),
                "logo": location.get("logo"),
            }
        )
    rows.sort(key=lambda x: x["distance_km"])
    return rows[:max(1, limit)]


def get_worker_safety_checks(worker_tasks: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    critical = [task for task in worker_tasks if float(task.get("severity_score", 0.0)) > 8.0]
    alerts = []
    for task in critical[:10]:
        alerts.append(
            {
                "report_id": task.get("report_id"),
                "summary": task.get("summary", "High risk task"),
                "priority": task.get("priority", "High"),
                "safety_guidance": "Use PPE and confirm area isolation before work.",
            }
        )
    return {
        "total_tasks": len(worker_tasks),
        "critical_task_count": len(critical),
        "alerts": alerts,
    }


def build_chatbot_role_context(
    role: str,
    complaints_data: Sequence[Dict[str, Any]],
    workers_data: Sequence[Dict[str, Any]],
    assignments_data: Sequence[Dict[str, Any]],
    municipal_locations: Sequence[Dict[str, Any]],
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    worker_tasks: Optional[Sequence[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    available_workers = get_available_workers(workers_data, assignments_data)
    open_problems = [
        {
            "report_id": row.get("report_id"),
            "category": row.get("category"),
            "priority": row.get("priority"),
            "severity_score": row.get("severity_score"),
            "status": row.get("status"),
            "summary": row.get("summary"),
        }
        for row in complaints_data
        if str(row.get("status")) in ACTIVE_STATUSES
    ]
    nearby_locations = get_nearby_municipal_locations(
        latitude, longitude, municipal_locations, limit=5
    )
    nearby_municipalities = get_nearby_municipal_locations(
        latitude, longitude, municipal_locations, limit=3, only_municipalities=True
    )

    role_normalized = role.lower()
    if role_normalized == "admin":
        return {
            "role": "Admin",
            "admin_insights": get_admin_insights(complaints_data),
            "user_problems": open_problems,
            "available_workers": available_workers,
            "nearby_municipal_locations": nearby_locations,
            "worker_safety_checks": get_worker_safety_checks(worker_tasks or []),
        }
    if role_normalized in {"municipaladmin", "municipal_admin"}:
        return {
            "role": "MunicipalAdmin",
            "user_problems": open_problems,
            "available_workers": available_workers,
        }
    if role_normalized in {"fieldworker", "worker"}:
        return {
            "role": "FieldWorker",
            "worker_safety_checks": get_worker_safety_checks(worker_tasks or []),
            "all_tasks": worker_tasks or [],
        }
    return {
        "role": "Citizen",
        "available_workers": available_workers,
        "nearby_municipal_locations": nearby_municipalities,
    }


# ============================================================================
# NEW FEATURES - ENHANCED FUNCTIONALITY
# ============================================================================


def get_escalation_candidates(
    complaints_data: Sequence[Dict[str, Any]],
    current_time: Optional[datetime] = None,
) -> List[Dict[str, Any]]:
    """
    Identify complaints that need escalation based on SLA violations.
    
    Args:
        complaints_data: List of complaint dictionaries
        current_time: Current timestamp (defaults to now)
    
    Returns:
        List of complaints requiring escalation with escalation details
    """
    if current_time is None:
        current_time = datetime.now()
    
    escalation_list = []
    
    for complaint in complaints_data:
        # Skip resolved or spam complaints
        status = str(complaint.get("status", ""))
        if status == "Resolved" or complaint.get("is_spam"):
            continue
        
        priority = complaint.get("priority", "Low")
        sla_hours = SLA_HOURS.get(priority, 168)
        
        # Parse created timestamp
        created_at = complaint.get("created_at")
        if not created_at:
            continue
        
        if isinstance(created_at, str):
            try:
                created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
            except ValueError:
                continue
        elif not isinstance(created_at, datetime):
            continue
        
        # Calculate time elapsed
        time_elapsed = current_time - created_at
        hours_elapsed = time_elapsed.total_seconds() / 3600
        
        # Check if SLA is breached
        if hours_elapsed > sla_hours:
            hours_overdue = hours_elapsed - sla_hours
            escalation_level = "Level 1"
            
            if hours_overdue > sla_hours * 2:
                escalation_level = "Level 3 - Critical"
            elif hours_overdue > sla_hours:
                escalation_level = "Level 2 - High"
            
            escalation_list.append({
                "report_id": complaint.get("report_id"),
                "category": complaint.get("category"),
                "priority": priority,
                "severity_score": complaint.get("severity_score"),
                "status": status,
                "sla_hours": sla_hours,
                "hours_elapsed": round(hours_elapsed, 1),
                "hours_overdue": round(hours_overdue, 1),
                "escalation_level": escalation_level,
                "summary": complaint.get("summary"),
                "zone": complaint.get("zone"),
                "department": complaint.get("department"),
            })
    
    # Sort by hours overdue (most critical first)
    escalation_list.sort(key=lambda x: x["hours_overdue"], reverse=True)
    
    return escalation_list


def recommend_worker_assignment(
    complaint: Dict[str, Any],
    workers_data: Sequence[Dict[str, Any]],
    assignments_data: Sequence[Dict[str, Any]],
    max_distance_km: float = 10.0,
) -> Optional[Dict[str, Any]]:
    """
    Recommend the best worker for a complaint based on:
    - Proximity to complaint location
    - Current workload
    - Specialization (if available)
    
    Args:
        complaint: Complaint dictionary with lat/lng
        workers_data: List of worker dictionaries
        assignments_data: List of current assignments
        max_distance_km: Maximum distance to consider workers
    
    Returns:
        Recommended worker with score and reasoning, or None
    """
    complaint_lat = complaint.get("latitude")
    complaint_lng = complaint.get("longitude")
    
    if complaint_lat is None or complaint_lng is None:
        # Fallback: recommend worker with least workload
        workload = defaultdict(int)
        for assignment in assignments_data:
            status = str(assignment.get("report_status", ""))
            if status in ACTIVE_STATUSES:
                worker_id = assignment.get("worker_id")
                if worker_id:
                    workload[worker_id] += 1
        
        min_workload = float('inf')
        best_worker = None
        for worker in workers_data:
            worker_id = worker.get("id")
            if worker_id and workload[worker_id] < min_workload:
                min_workload = workload[worker_id]
                best_worker = worker
        
        if best_worker:
            return {
                "worker_id": best_worker.get("id"),
                "worker_name": best_worker.get("name"),
                "score": 50.0,
                "current_workload": int(min_workload),
                "distance_km": None,
                "reasoning": "Recommended based on lowest workload (location not available)",
            }
        return None
    
    # Calculate workload for each worker
    workload = defaultdict(int)
    for assignment in assignments_data:
        status = str(assignment.get("report_status", ""))
        if status in ACTIVE_STATUSES:
            worker_id = assignment.get("worker_id")
            if worker_id:
                workload[worker_id] += 1
    
    # Score each worker
    candidates = []
    category = complaint.get("category", "Others")
    
    for worker in workers_data:
        worker_id = worker.get("id")
        worker_lat = worker.get("latitude")
        worker_lng = worker.get("longitude")
        
        if not isinstance(worker_id, int):
            continue
        
        # Calculate distance if location available
        distance = None
        distance_score = 50.0  # Default if no location
        
        if worker_lat is not None and worker_lng is not None:
            distance = _haversine_km(
                float(complaint_lat), float(complaint_lng),
                float(worker_lat), float(worker_lng)
            )
            
            # Skip workers too far away
            if distance > max_distance_km:
                continue
            
            # Distance score: closer is better (0-50 points)
            distance_score = max(0, 50 * (1 - distance / max_distance_km))
        
        # Workload score: fewer tasks is better (0-30 points)
        current_workload = workload[worker_id]
        workload_score = max(0, 30 - (current_workload * 5))
        
        # Specialization score (0-20 points)
        specialization_score = 10.0  # Default
        worker_specialization = worker.get("specialization")
        if worker_specialization:
            if category in worker_specialization or worker_specialization == category:
                specialization_score = 20.0
        
        total_score = distance_score + workload_score + specialization_score
        
        candidates.append({
            "worker_id": worker_id,
            "worker_name": worker.get("name", "Unknown"),
            "worker_phone": worker.get("phone"),
            "score": round(total_score, 2),
            "distance_km": round(distance, 2) if distance else None,
            "current_workload": current_workload,
            "specialization": worker_specialization,
        })
    
    if not candidates:
        return None
    
    # Return best candidate
    best = max(candidates, key=lambda x: x["score"])
    
    reasoning_parts = []
    if best["distance_km"] is not None:
        reasoning_parts.append(f"{best['distance_km']}km away")
    reasoning_parts.append(f"{best['current_workload']} active tasks")
    if best.get("specialization"):
        reasoning_parts.append(f"specialized in {best['specialization']}")
    
    best["reasoning"] = f"Best match: {', '.join(reasoning_parts)}"
    
    return best


def analyze_trends(
    complaints_data: Sequence[Dict[str, Any]],
    time_window_days: int = 30,
    current_time: Optional[datetime] = None,
) -> Dict[str, Any]:
    """
    Analyze complaint trends over a time window.
    
    Args:
        complaints_data: List of complaint dictionaries
        time_window_days: Number of days to analyze
        current_time: Current timestamp (defaults to now)
    
    Returns:
        Dictionary with trend analysis
    """
    if current_time is None:
        current_time = datetime.now()
    
    cutoff_time = current_time - timedelta(days=time_window_days)
    
    # Filter recent complaints
    recent_complaints = []
    for complaint in complaints_data:
        created_at = complaint.get("created_at")
        if not created_at:
            continue
        
        if isinstance(created_at, str):
            try:
                created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
            except ValueError:
                continue
        elif not isinstance(created_at, datetime):
            continue
        
        if created_at >= cutoff_time:
            recent_complaints.append({**complaint, "parsed_time": created_at})
    
    if not recent_complaints:
        return {
            "time_window_days": time_window_days,
            "total_complaints": 0,
            "daily_average": 0.0,
            "trend_direction": "stable",
            "category_trends": {},
            "zone_trends": {},
            "priority_distribution": {},
        }
    
    # Category trends
    category_counts = defaultdict(int)
    for complaint in recent_complaints:
        category = complaint.get("category", "Others")
        category_counts[category] += 1
    
    # Zone trends
    zone_counts = defaultdict(int)
    for complaint in recent_complaints:
        zone = complaint.get("zone", "Unknown")
        zone_counts[zone] += 1
    
    # Priority distribution
    priority_counts = defaultdict(int)
    for complaint in recent_complaints:
        priority = complaint.get("priority", "Low")
        priority_counts[priority] += 1
    
    # Calculate daily average
    total = len(recent_complaints)
    daily_avg = total / time_window_days
    
    # Determine trend direction (simple: compare first half vs second half)
    midpoint = cutoff_time + timedelta(days=time_window_days / 2)
    first_half = sum(1 for c in recent_complaints if c["parsed_time"] < midpoint)
    second_half = total - first_half
    
    if second_half > first_half * 1.2:
        trend_direction = "increasing"
    elif second_half < first_half * 0.8:
        trend_direction = "decreasing"
    else:
        trend_direction = "stable"
    
    return {
        "time_window_days": time_window_days,
        "total_complaints": total,
        "daily_average": round(daily_avg, 2),
        "trend_direction": trend_direction,
        "category_trends": dict(sorted(category_counts.items(), key=lambda x: x[1], reverse=True)),
        "zone_trends": dict(sorted(zone_counts.items(), key=lambda x: x[1], reverse=True)),
        "priority_distribution": dict(priority_counts),
    }


def group_related_complaints(
    complaints_data: Sequence[Dict[str, Any]],
    distance_threshold_km: float = 0.5,
    similarity_threshold: float = 0.6,
) -> List[List[Dict[str, Any]]]:
    """
    Group complaints that are geographically close and semantically similar.
    
    Args:
        complaints_data: List of complaint dictionaries
        distance_threshold_km: Max distance to consider complaints related
        similarity_threshold: Min text similarity (0-1) to group complaints
    
    Returns:
        List of complaint groups (each group is a list of complaints)
    """
    # Filter complaints with location data
    located_complaints = [
        c for c in complaints_data
        if c.get("latitude") is not None and c.get("longitude") is not None
        and not c.get("is_spam")
    ]
    
    if len(located_complaints) < 2:
        return [[c] for c in located_complaints]
    
    # Build groups
    groups = []
    used_indices = set()
    
    for i, complaint1 in enumerate(located_complaints):
        if i in used_indices:
            continue
        
        group = [complaint1]
        used_indices.add(i)
        
        lat1 = float(complaint1["latitude"])
        lng1 = float(complaint1["longitude"])
        text1 = _clean_for_similarity(complaint1.get("description", ""))
        
        for j, complaint2 in enumerate(located_complaints[i+1:], start=i+1):
            if j in used_indices:
                continue
            
            lat2 = float(complaint2["latitude"])
            lng2 = float(complaint2["longitude"])
            
            # Check distance
            distance = _haversine_km(lat1, lng1, lat2, lng2)
            if distance > distance_threshold_km:
                continue
            
            # Check text similarity
            text2 = _clean_for_similarity(complaint2.get("description", ""))
            similarity = difflib.SequenceMatcher(None, text1, text2).ratio()
            
            if similarity >= similarity_threshold:
                group.append(complaint2)
                used_indices.add(j)
        
        groups.append(group)
    
    # Sort groups by size (largest first)
    groups.sort(key=len, reverse=True)
    
    return groups


def calculate_sla_compliance(
    complaints_data: Sequence[Dict[str, Any]],
    current_time: Optional[datetime] = None,
) -> Dict[str, Any]:
    """
    Calculate SLA compliance rates by priority and category.
    
    Args:
        complaints_data: List of complaint dictionaries
        current_time: Current timestamp (defaults to now)
    
    Returns:
        Dictionary with SLA compliance metrics
    """
    if current_time is None:
        current_time = datetime.now()
    
    compliance_by_priority = defaultdict(lambda: {"total": 0, "compliant": 0, "breached": 0})
    compliance_by_category = defaultdict(lambda: {"total": 0, "compliant": 0, "breached": 0})
    
    for complaint in complaints_data:
        if complaint.get("is_spam"):
            continue
        
        priority = complaint.get("priority", "Low")
        category = complaint.get("category", "Others")
        sla_hours = SLA_HOURS.get(priority, 168)
        
        created_at = complaint.get("created_at")
        if not created_at:
            continue
        
        if isinstance(created_at, str):
            try:
                created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
            except ValueError:
                continue
        elif not isinstance(created_at, datetime):
            continue
        
        # For resolved complaints, use resolution time
        # For active complaints, use current time
        status = complaint.get("status")
        if status == "Resolved":
            resolved_at = complaint.get("resolved_at")
            if resolved_at:
                if isinstance(resolved_at, str):
                    try:
                        resolved_at = datetime.fromisoformat(resolved_at.replace('Z', '+00:00'))
                    except ValueError:
                        resolved_at = current_time
                elif not isinstance(resolved_at, datetime):
                    resolved_at = current_time
            else:
                resolved_at = current_time
            
            time_taken = (resolved_at - created_at).total_seconds() / 3600
        else:
            time_taken = (current_time - created_at).total_seconds() / 3600
        
        compliance_by_priority[priority]["total"] += 1
        compliance_by_category[category]["total"] += 1
        
        if time_taken <= sla_hours:
            compliance_by_priority[priority]["compliant"] += 1
            compliance_by_category[category]["compliant"] += 1
        else:
            compliance_by_priority[priority]["breached"] += 1
            compliance_by_category[category]["breached"] += 1
    
    # Calculate rates
    priority_rates = {}
    for priority, data in compliance_by_priority.items():
        total = data["total"]
        if total > 0:
            priority_rates[priority] = {
                "total": total,
                "compliant": data["compliant"],
                "breached": data["breached"],
                "compliance_rate": round(data["compliant"] / total * 100, 2),
            }
    
    category_rates = {}
    for category, data in compliance_by_category.items():
        total = data["total"]
        if total > 0:
            category_rates[category] = {
                "total": total,
                "compliant": data["compliant"],
                "breached": data["breached"],
                "compliance_rate": round(data["compliant"] / total * 100, 2),
            }
    
    # Calculate overall
    total_all = sum(d["total"] for d in compliance_by_priority.values())
    compliant_all = sum(d["compliant"] for d in compliance_by_priority.values())
    
    return {
        "overall_compliance_rate": round(compliant_all / total_all * 100, 2) if total_all > 0 else 0.0,
        "by_priority": priority_rates,
        "by_category": category_rates,
    }


def generate_citizen_response(
    complaint: Dict[str, Any],
    status: str,
    worker_name: Optional[str] = None,
    estimated_resolution: Optional[str] = None,
) -> str:
    """
    Generate appropriate response message for citizens based on complaint status.
    
    Args:
        complaint: Complaint dictionary
        status: Current status of the complaint
        worker_name: Name of assigned worker (if any)
        estimated_resolution: Estimated resolution time
    
    Returns:
        Formatted response message
    """
    report_id = complaint.get("report_id", "N/A")
    category = complaint.get("category", "your concern")
    
    templates = {
        "Pending": f"Thank you for reporting {category} (ID: {report_id}). Your complaint has been received and is pending review. We will update you soon.",
        
        "Assigned": f"Your complaint about {category} (ID: {report_id}) has been assigned to {worker_name or 'a field worker'}. {f'Expected resolution: {estimated_resolution}.' if estimated_resolution else 'They will address it soon.'}",
        
        "In Progress": f"Good news! Work on your {category} complaint (ID: {report_id}) is currently in progress. {f'{worker_name} is ' if worker_name else 'Our team is '}working to resolve it. {f'Estimated completion: {estimated_resolution}.' if estimated_resolution else 'We appreciate your patience.'}",
        
        "Verification Pending": f"The work on your {category} complaint (ID: {report_id}) has been completed and is pending verification. We'll confirm resolution shortly.",
        
        "Resolved": f"Your complaint about {category} (ID: {report_id}) has been successfully resolved. Thank you for helping us improve our city! If the issue persists, please report again.",
        
        "Rejected": f"We've reviewed your submission (ID: {report_id}) regarding {category}. Unfortunately, this falls outside our service scope. Please contact the appropriate department for assistance.",
    }
    
    return templates.get(status, f"Your complaint (ID: {report_id}) status: {status}")


def estimate_resolution_cost(complaint: Dict[str, Any]) -> Dict[str, Any]:
    """
    Estimate the cost to resolve a complaint based on category and severity.
    
    Args:
        complaint: Complaint dictionary
    
    Returns:
        Dictionary with cost estimate and breakdown
    """
    category = complaint.get("category", "Others")
    severity = float(complaint.get("severity_score", 5.0))
    
    cost_params = ESTIMATED_COSTS.get(category, ESTIMATED_COSTS["Others"])
    base_cost = cost_params["base"]
    per_severity_cost = cost_params["per_severity"]
    
    # Calculate total cost
    total_cost = base_cost + (severity * per_severity_cost)
    
    # Add contingency for high severity
    if severity >= 8.0:
        contingency = total_cost * 0.2  # 20% contingency for critical issues
        total_cost += contingency
    else:
        contingency = 0
    
    return {
        "category": category,
        "severity_score": severity,
        "base_cost": base_cost,
        "severity_cost": round(severity * per_severity_cost, 2),
        "contingency": round(contingency, 2),
        "estimated_total": round(total_cost, 2),
        "currency": "INR",  # Adjust as needed
    }


def compare_periods(
    current_data: Sequence[Dict[str, Any]],
    historical_data: Sequence[Dict[str, Any]],
    period_name: str = "Current vs Previous",
) -> Dict[str, Any]:
    """
    Compare metrics between two time periods.
    
    Args:
        current_data: Complaints from current period
        historical_data: Complaints from previous period
        period_name: Name for the comparison
    
    Returns:
        Dictionary with comparative metrics
    """
    def calculate_metrics(data):
        if not data:
            return {
                "total": 0,
                "avg_severity": 0.0,
                "critical_count": 0,
                "high_count": 0,
                "resolved_count": 0,
                "resolution_rate": 0.0,
            }
        
        total = len(data)
        severities = [float(c.get("severity_score", 0)) for c in data]
        avg_severity = statistics.mean(severities) if severities else 0.0
        
        critical = sum(1 for c in data if c.get("priority") == "Critical")
        high = sum(1 for c in data if c.get("priority") == "High")
        resolved = sum(1 for c in data if c.get("status") == "Resolved")
        
        return {
            "total": total,
            "avg_severity": round(avg_severity, 2),
            "critical_count": critical,
            "high_count": high,
            "resolved_count": resolved,
            "resolution_rate": round(resolved / total * 100, 2) if total > 0 else 0.0,
        }
    
    current_metrics = calculate_metrics(current_data)
    historical_metrics = calculate_metrics(historical_data)
    
    # Calculate changes
    def calc_change(current, historical):
        if historical == 0:
            return 0.0 if current == 0 else 100.0
        return round(((current - historical) / historical) * 100, 2)
    
    changes = {
        "total_change_pct": calc_change(current_metrics["total"], historical_metrics["total"]),
        "severity_change_pct": calc_change(current_metrics["avg_severity"], historical_metrics["avg_severity"]),
        "critical_change_pct": calc_change(current_metrics["critical_count"], historical_metrics["critical_count"]),
        "resolution_rate_change_pct": calc_change(current_metrics["resolution_rate"], historical_metrics["resolution_rate"]),
    }
    
    return {
        "period_name": period_name,
        "current_period": current_metrics,
        "previous_period": historical_metrics,
        "changes": changes,
        "trends": {
            "complaints": "increasing" if changes["total_change_pct"] > 10 else ("decreasing" if changes["total_change_pct"] < -10 else "stable"),
            "severity": "worsening" if changes["severity_change_pct"] > 5 else ("improving" if changes["severity_change_pct"] < -5 else "stable"),
            "performance": "improving" if changes["resolution_rate_change_pct"] > 5 else ("declining" if changes["resolution_rate_change_pct"] < -5 else "stable"),
        },
    }


__all__ = [
    "AnalysisResult",
    "analyze_complaint",
    "get_chatbot_smalltalk_reply",
    "get_admin_insights",
    "recommend_action",
    "get_municipal_action_view",
    "get_worker_task_view",
    "get_citizen_feedback",
    "get_available_workers",
    "get_nearby_municipal_locations",
    "get_worker_safety_checks",
    "build_chatbot_role_context",
    # New functions
    "get_escalation_candidates",
    "recommend_worker_assignment",
    "analyze_trends",
    "group_related_complaints",
    "calculate_sla_compliance",
    "generate_citizen_response",
    "estimate_resolution_cost",
    "compare_periods",
]