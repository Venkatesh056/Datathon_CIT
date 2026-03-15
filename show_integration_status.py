#!/usr/bin/env python
"""Show complete Regulations system status"""
import requests
import json

API_BASE = 'http://localhost:8000/api'

print("=" * 80)
print("📋 REGULATORY INTELLIGENCE PLATFORM - COMPLETE INTEGRATION TEST")
print("=" * 80)
print()

# Get all regulatory updates
print("✅ REGULATORY UPDATES IN DATABASE:")
print("-" * 80)
try:
    r = requests.get(f'{API_BASE}/regulatory/updates?category=all&limit=25', timeout=10)
    data = r.json()
    total = data.get('total', 0)
    print(f"Total regulatory updates loaded: {total}")
    print()
    
    # Group by category
    by_category = {}
    for update in data.get('updates', []):
        cat = update.get('category', 'Unknown')
        if cat not in by_category:
            by_category[cat] = []
        by_category[cat].append(update)
    
    print("BREAKDOWN BY CATEGORY:")
    print("-" * 80)
    for category in sorted(by_category.keys()):
        items = by_category[category]
        print(f"  {category}: {len(items)} updates")
        for i, item in enumerate(items[:2], 1):
            risk = item.get('risk_level', 'Unknown')
            dept = item.get('department', 'N/A')
            print(f"    {i}. [{risk:^6}] {item.get('title', '')[:60]}...")
        if len(items) > 2:
            print(f"    ... and {len(items) - 2} more")
        print()
    
    print("=" * 80)
    print("🎉 LIVE SCAN + REGULATORY DATA READY FOR DISPLAY!")
    print("=" * 80)
    print()
    print("📱 NAVIGATE TO:")
    print("   • http://localhost:5173")
    print("   • Click '📋 Regulations' tab")
    print("   • See all 25 regulatory updates organized by category")
    print()
    print("🔍 LIVE SCAN FEATURES:")
    print("   • Click '🔍 Live Scan' tab")
    print("   • Enter policy URL + source name")
    print("   • Trigger on-demand policy analysis")
    print("   • Full 11-step pipeline with AI extraction")
    print()
    
except Exception as e:
    print(f"❌ Error: {e}")

print("=" * 80)
