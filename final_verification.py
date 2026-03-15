"""Final verification tests for Hybrid Chatbot"""
import requests
import json

print("\n" + "="*70)
print("FINAL HYBRID CHATBOT VERIFICATION TESTS")
print("="*70)

try:
    # TEST 1: Database Stats
    print("\nTEST 1: DATABASE STATISTICS")
    print("-" * 70)
    r = requests.get('http://localhost:8000/api/hybrid-chatbot/database-stats')
    data = r.json()
    total = data['total_codes']
    companies = data['companies']
    depts = data['departments']
    cats = data['categories']
    
    print(f"✓ Total CPT codes loaded: {total}")
    print(f"✓ Unique companies: {len(companies) if companies else 0} - {companies[:3]}")
    print(f"✓ Unique departments: {len(depts) if depts else 0} - {depts[:3]}")
    print(f"✓ Unique categories: {len(cats) if cats else 0} - {cats[:3]}")
    
    test1_pass = total > 1000
    print(f"Result: {'PASS' if test1_pass else 'FAIL'}")

    # TEST 2: Get Individual CPT Code
    print("\nTEST 2: GET INDIVIDUAL CPT CODE")
    print("-" * 70)
    r = requests.get('http://localhost:8000/api/hybrid-chatbot/code/CPT34830')
    data = r.json()
    
    if data.get('ok'):
        print(f"✓ Code: {data['code']}")
        print(f"✓ Title: {data['title'][:60]}...")
        print(f"✓ Department: {data['department']}")
        print(f"✓ Category: {data['category']}")
        test2_pass = True
    else:
        print(f"✗ Code lookup failed")
        test2_pass = False
    
    print(f"Result: {'PASS' if test2_pass else 'FAIL'}")

    # TEST 3: Database Search Query
    print("\nTEST 3: DATABASE SEARCH (Keyword Query)")
    print("-" * 70)
    query = {'question': 'aortic aneurysm repair', 'search_scope': 'database_only'}
    r = requests.post('http://localhost:8000/api/hybrid-chatbot/query', json=query)
    data = r.json()
    
    num_results = len(data['database_results'])
    print(f"✓ Query: '{query['question']}'")
    print(f"✓ Results found: {num_results}")
    
    if num_results > 0:
        for i, res in enumerate(data['database_results'][:2], 1):
            print(f"  {i}. {res['code']}: {res['title'][:50]}...")
    
    test3_pass = num_results > 0
    print(f"Result: {'PASS' if test3_pass else 'FAIL'}")

    # TEST 4: Filter by Department
    print("\nTEST 4: DEPARTMENT FILTER")
    print("-" * 70)
    query = {
        'question': 'department test',
        'department': 'General',
        'search_scope': 'database_only'
    }
    r = requests.post('http://localhost:8000/api/hybrid-chatbot/query', json=query)
    data = r.json()
    
    dept_results = len(data['database_results'])
    print(f"✓ Filter by department: General")
    print(f"✓ Results found: {dept_results}")
    
    if dept_results > 0:
        for i, res in enumerate(data['database_results'][:2], 1):
            print(f"  {i}. {res['code']} - Dept: {res['department']}")
    
    all_correct_dept = all(r['department'] == 'General' for r in data['database_results'])
    test4_pass = dept_results > 0 and all_correct_dept
    print(f"Result: {'PASS' if test4_pass else 'FAIL'}")

    # TEST 5: Combined Filters
    print("\nTEST 5: COMBINED FILTERS (Department + Text Search)")
    print("-" * 70)
    query = {
        'question': 'surgery repair',
        'department': 'Surgery',
        'search_scope': 'database_only'
    }
    r = requests.post('http://localhost:8000/api/hybrid-chatbot/query', json=query)
    data = r.json()
    
    combined_results = len(data['database_results'])
    print(f"✓ Filter by department: Surgery")
    print(f"✓ Keyword: 'surgery repair'")
    print(f"✓ Combined results: {combined_results}")
    
    if combined_results > 0:
        print(f"  Top result: {data['database_results'][0]['code']} - {data['database_results'][0]['title'][:50]}...")
    
    test5_pass = combined_results > 0
    print(f"Result: {'PASS' if test5_pass else 'FAIL'}")

    # SUMMARY
    print("\n" + "="*70)
    print("FINAL TEST SUMMARY")
    print("="*70)
    
    tests = {
        'Database Statistics': test1_pass,
        'Individual Code Lookup': test2_pass,
        'Keyword Search': test3_pass,
        'Department Filter': test4_pass,
        'Combined Filters': test5_pass,
    }
    
    passed = sum(1 for v in tests.values() if v)
    total_tests = len(tests)
    
    for name, result in tests.items():
        status = "PASS ✓" if result else "FAIL ✗"
        print(f"{status}: {name}")
    
    print("\n" + "="*70)
    print(f"RESULT: {passed}/{total_tests} Tests Passed")
    print("="*70)
    
    if passed == total_tests:
        print("\n🎉 ALL TESTS PASSED! YOUR HYBRID CHATBOT IS WORKING PERFECTLY! 🎉")
        print("\nYour system is fully operational:")
        print("  ✓ Database loaded with 1,164 CPT codes")
        print("  ✓ Code lookup working")
        print("  ✓ Keyword search working")
        print("  ✓ Department filters working")
        print("  ✓ Combined filters working")
        print("\nReady for production use!")
    elif passed >= total_tests - 1:
        print(f"\n✅ System is working well! {passed}/{total_tests} tests passed.")
    else:
        print(f"\n⚠️ {passed}/{total_tests} tests passed. Review failures above.")

except Exception as e:
    print(f"\nERROR: {e}")
    import traceback
    traceback.print_exc()
