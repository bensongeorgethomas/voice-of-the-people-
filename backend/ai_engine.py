from textblob import TextBlob
import models
import os
from google.cloud import vision

# ------------------------------------------------
# CREATE CLIENT ONCE (Production Pattern)
# ------------------------------------------------

vision_client = None
init_error = None

try:
    vision_client = vision.ImageAnnotatorClient()
except Exception as e:
    # Capture error for debugging
    init_error = str(e)
    print(f"Warning: Vision Client Init Failed: {e}")

# ------------------------------------------------
# PRIORITY PREDICTION (Text-based)
# ------------------------------------------------

def predict_priority(category: str, description: str) -> str:
    text = f"{category} {description}"
    blob = TextBlob(text)

    critical_indicators = ["fire", "explosion", "blood", "gas leak", "collapsed"]

    if any(w in text.lower() for w in critical_indicators):
        return models.Priority.HIGH

    sentiment_score = blob.sentiment.polarity
    
    # -1 (negative/angry) to 1 (positive/happy)
    if sentiment_score < -0.5:
        return models.Priority.HIGH
    elif sentiment_score < 0:
        return models.Priority.MEDIUM
    else:
        return models.Priority.LOW

# ------------------------------------------------
# MUNICIPAL LABEL MAP (AUTO CLASSIFICATION)
# ------------------------------------------------

ISSUE_MAP = {
    "road_damage": ["road", "asphalt", "pothole", "crack", "debris", "tar"],
    "waste": ["garbage", "trash", "waste", "dump", "litter", "rubbish", "plastic"],
    "water_issue": ["flood", "water", "drainage", "sewage", "leak", "pipe", "puddle"],
    "electrical": ["streetlight", "power", "pole", "transformer", "cable", "wire"],
    "construction": ["construction", "building", "scaffold", "bricks", "cement"],
    "obstruction": ["tree", "fallen tree", "blockage", "branch"],
    "pest": ["rat", "mouse", "insect", "mosquito"]
}

def classify_issue(labels):
    """
    Auto-detect civic issue type from labels.
    """
    for issue, keywords in ISSUE_MAP.items():
        if any(label in keywords for label in labels):
            return issue
    
    return "general"

# ------------------------------------------------
# IMAGE ANALYSIS (REAL AI)
# ------------------------------------------------

def analyze_image(image_path: str) -> dict:
    """
    Uses Google Vision to:
    ✔ Detect unsafe content
    ✔ Extract labels
    ✔ Classify civic issue
    ✔ Generate confidence
    """
    if not vision_client:
        return {
            "valid": False,
            "reason": f"AI System Unavailable (Client Init Failed): {init_error}",
            "confidence": 0.0,
            "tags": [],
            "issue_type": None
        }

    try:
        with open(image_path, "rb") as image_file:
            content = image_file.read()

        image = vision.Image(content=content)

        # ------------------------------------------------
        # SAFE SEARCH (Moderation)
        # ------------------------------------------------

        safe_search = vision_client.safe_search_detection(
            image=image
        ).safe_search_annotation

        blocked_levels = [
            vision.Likelihood.LIKELY,
            vision.Likelihood.VERY_LIKELY
        ]

        if (
            safe_search.adult in blocked_levels
            or safe_search.violence in blocked_levels
            or safe_search.racy in blocked_levels
            or safe_search.medical in blocked_levels
        ):
            return {
                "valid": False,
                "reason": "Image flagged for inappropriate content (violence, adult, or medical).",
                "confidence": 0.98,
                "tags": [],
                "issue_type": None
            }

        # ------------------------------------------------
        # LABEL DETECTION
        # ------------------------------------------------

        response = vision_client.label_detection(image=image)
        
        # Filter for moderately confident labels
        labels = [
            label.description.lower()
            for label in response.label_annotations
            if label.score > 0.60 
        ]

        if not labels:
            return {
                "valid": False,
                "reason": "No meaningful objects detected.",
                "confidence": 0.60,
                "tags": [],
                "issue_type": None
            }

        # ------------------------------------------------
        # AUTO CLASSIFICATION
        # ------------------------------------------------

        issue_type = classify_issue(labels)

        # Confidence logic
        relevant = issue_type != "general"
        confidence = 0.92 if relevant else 0.70

        return {
            "valid": True,
            "reason": "Image passed AI validation.",
            "confidence": confidence,
            "tags": labels[:8], # Return top 8
            "issue_type": issue_type
        }

    except Exception as e:
        # NEVER auto-approve on AI failure
        return {
            "valid": False,
            "reason": "AI unavailable — manual review required.",
            "confidence": 0.0,
            "tags": [],
            "issue_type": None,
            "error": str(e)[:100]
        }
