"""
Debug script to inspect what's actually in the MongoDB database
"""

from db import get_db
import json

db = get_db()

print("="*70)
print("MONGODB DATABASE INSPECTION")
print("="*70)

# Check CPT codes master collection
print("\n1. CPT CODES MASTER COLLECTION:")
count = db.cpt_codes_master.count_documents({})
print(f"   Total documents: {count}")

# Get first document
if count > 0:
    first_doc = db.cpt_codes_master.find_one({})
    print(f"\n   Sample document:")
    for key, value in first_doc.items():
        if key != '_id':
            print(f"      {key}: {str(value)[:80]}")

# Get distinct values
print(f"\n   Distinct source_organization values:")
companies = db.cpt_codes_master.distinct('source_organization')
print(f"      Found {len(companies)}: {companies}")

print(f"\n   Distinct department values:")
departments = db.cpt_codes_master.distinct('department')
print(f"      Found {len(departments)}: {departments}")

print(f"\n   Distinct category values:")
categories = db.cpt_codes_master.distinct('category')
print(f"      Found {len(categories)}: {categories}")

# Try searching
print(f"\n2. SEARCH TESTS:")

# Test 1: Find all with no filter
results = list(db.cpt_codes_master.find({}).limit(5))
print(f"   Documents with no filter (limit 5): {len(results)}")

# Test 2: Search by code
code_search = list(db.cpt_codes_master.find({"code": {"$regex": "CPT", "$options": "i"}}).limit(3))
print(f"   Search by code regex 'CPT': {len(code_search)} results")
if code_search:
    for doc in code_search:
        print(f"      - {doc.get('code')}: {doc.get('title')}")

# Test 3: Search by company
uh_search = list(db.cpt_codes_master.find({"source_organization": "UnitedHealth"}).limit(3))
print(f"   Search by company 'UnitedHealth': {len(uh_search)} results")
if uh_search:
    for doc in uh_search:
        print(f"      - {doc.get('code')}: {doc.get('company', doc.get('source_organization'))}")

# Test 4: Keyword search (if text index exists)
print(f"\n3. TEXT INDEX TESTS:")
try:
    indexes = db.cpt_codes_master.index_information()
    print(f"   Indexes on collection: {list(indexes.keys())}")
    
    if any('text' in str(v) for v in indexes.values()):
        keyword_search = list(db.cpt_codes_master.find(
            {"$text": {"$search": "prior authorization"}}
        ).limit(3))
        print(f"   Text search 'prior authorization': {len(keyword_search)} results")
        if keyword_search:
            for doc in keyword_search:
                print(f"      - {doc.get('code')}: {doc.get('title')}")
except Exception as e:
    print(f"   Text search error: {e}")

# Test 5: Check field contents for nulls/empty
print(f"\n4. DATA QUALITY CHECK:")
null_companies = db.cpt_codes_master.count_documents({"source_organization": ""})
null_depts = db.cpt_codes_master.count_documents({"department": ""})
null_cats = db.cpt_codes_master.count_documents({"category": ""})

print(f"   Empty source_organization: {null_companies}")
print(f"   Empty department: {null_depts}")
print(f"   Empty category: {null_cats}")

# Try a raw query to find UnitedHealth
print(f"\n5. RAW QUERIES:")
for_uh = db.cpt_codes_master.find_one({"source_organization": {"$exists": True, "$ne": ""}})
if for_uh:
    print(f"   Found non-empty source_organization: {for_uh['source_organization']}")
    # Now search for that
    its_results = list(db.cpt_codes_master.find({"source_organization": for_uh['source_organization']}).limit(2))
    print(f"   Found {len(its_results)} documents with that value")
else:
    print(f"   All source_organization values are empty!")

print("\n" + "="*70)
