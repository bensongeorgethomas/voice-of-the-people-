"""
Quick test to demonstrate the 'Amateur Professional' civic intelligence features.
"""

import sys
sys.path.insert(0, 'd:/html/ai')

# Standard library imports first
import re
from datetime import datetime
import json

# Local module import
from civic_intelligence import analyze_complaint

# Test cases demonstrating the college project "Smart" features
test_cases = [
    {
        "name": "Urgent Keyword Scenario (High Priority)",
        "text": "There was a major accident on MG Road with blood everywhere. Need help!",
        "latitude": 12.9716, 
        "longitude": 77.5946,
        "nearby_count": 0
    },
    {
        "name": "Sanitation + Negative Sentiment (Force Medium Priority)",
        "text": "The garbage smell is terrible in Defense Colony. It is disgusting.",
        "latitude": 12.9750, 
        "longitude": 77.5950,
        "nearby_count": 5  # Should increase severity
    },
    {
        "name": "Smart Entity Extraction Demo",
        "text": "Please fix the broken streetlight on Fifth Avenue near Central Park.",
        "latitude": 12.9800,
        "longitude": 77.6000,
        "nearby_count": 2
    },
    {
        "name": "Spam Detection",
        "text": "BUY NOW!!! CLICK HERE!!! " * 5,
        "nearby_count": 0
    }
]

print("=== CIVIC INTELLIGENCE MODULE - COLLEGE PROJECT DEMO ===\n")

for i, test in enumerate(test_cases, 1):
    print(f"\n{'='*70}")
    print(f"TEST CASE {i}: {test['name']}")
    print(f"{'='*70}")
    print(f"Input: {test['text'][:80]}...")
    
    # Simple call with text and nearby logic
    result = analyze_complaint(
        text=test['text'],
        nearby_complaints_count=test.get('nearby_count', 0)
    )
    
    print(f"\n📊 CLASSIFICATION:")
    print(f"  Category: {result['category']}")
    print(f"  Department: {result['department']}")
    print(f"  Priority: {result['priority']}")
    print(f"  Sentiment: {result['sentiment']}")
    print(f"  Spam: {'YES ⚠️' if result['is_spam'] else 'NO ✓'}")
    
    if not result['is_spam']:
        print(f"\n🧠 SMART FEATURES:")
        print(f"  Severity Score: {result['severity_score']}/10")
        print(f"  Predicted Resolution: {result['predicted_resolution_time']}")
        print(f"  Summary (Auto-Corrected): \"{result['summary']}\"")
        
        print(f"\n📍 EXTRACTED ENTITIES (Regex):")
        if result['tags']:
            print(f"  Found: {', '.join(result['tags'])}")
        else:
            print("  (None detected)")
            
        print(f"\n🔥 HOTSPOT STATUS: {'YES (Cluster Detected)' if result['hotspot_flag'] else 'NO'}")

print(f"\n\n{'='*70}")
print("✅ Demo completed! The module now uses:")
print("  • TextBlob for sentiment polarity")
print("  • Regex for smart location extraction")
print("  • Heuristic priority rules (e.g. Sanitation + Angry = Medium)")
print("  • Calculated resolution estimates based on severity")
print(f"{'='*70}\n")
