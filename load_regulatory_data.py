#!/usr/bin/env python
"""Load regulatory updates CSV data into MongoDB"""
import csv
import json
from datetime import datetime
from pymongo import MongoClient

# CSV data
csv_data = """id,title,category,department,source_name,regulatory_body,code_type,code,policy_change_type,purpose,risk_level,impact_type,effective_date
1,Colonoscopy Surveillance Interval Policy Update,Reimbursement,Gastroenterology,UnitedHealthcare,Insurance,CPT,45378,POLICY_CHANGE,COVERAGE_RESTRICTED,Medium,Billing Impact,2026-04-01
2,MRI Brain Documentation Requirements Tightened,Reimbursement,Neurology,Aetna,Insurance,CPT,70553,POLICY_CHANGE,PA_REQUIRED,High,Claim Denial Risk,2026-04-02
3,Prior Auth Removed Routine Lab Panels,Reimbursement,Laboratory,BCBS,Insurance,CPT,80053,POLICY_CHANGE,PA_REMOVED,Low,Operational Improvement,2026-04-03
4,Emergency Department Level 5 Audit Program,Compliance,Emergency Medicine,CMS,Government,CPT,99285,POLICY_CHANGE,POLICY_UPDATE,High,Audit Risk,2026-04-05
5,Continuous Glucose Monitor Coverage Restriction,Reimbursement,Endocrinology,Medicare,Insurance,CPT,95250,POLICY_CHANGE,COVERAGE_RESTRICTED,High,Billing Impact,2026-04-06
6,Prior Authorization Added Total Knee Arthroplasty,Reimbursement,Orthopedics,Aetna,Insurance,CPT,27447,POLICY_CHANGE,PA_REQUIRED,High,Claim Delay Risk,2026-04-08
7,Modifier 25 Requirement Expansion,Reimbursement,Internal Medicine,CMS,Government,CPT,99213,POLICY_CHANGE,POLICY_UPDATE,Medium,Billing Impact,2026-04-10
8,Physician Fee Schedule Conversion Factor Reduction,Reimbursement,Family Medicine,CMS,Government,OTHER,CF,POLICY_CHANGE,FEE_DECREASE,High,Revenue Impact,2026-04-12
9,Step Therapy Requirement CGM Before Insulin Pump,Reimbursement,Endocrinology,UnitedHealthcare,Insurance,OTHER,STEP_THERAPY,POLICY_CHANGE,COVERAGE_RESTRICTED,Medium,Treatment Delay,2026-04-13
10,Cardiac CT Angiography Coverage Added CAD Diagnosis,Reimbursement,Cardiology,BlueCross,Insurance,CPT,75574,POLICY_CHANGE,COVERAGE_ADDED,Low,Clinical Expansion,2026-04-14
11,New Oncology Drug Safety Alert,Medical Safety,Oncology,FDA,Government,OTHER,DRUG_ALERT,SAFETY_ALERT,safety_alert,High,Patient Safety Risk,2026-04-15
12,CDC Infectious Disease Lab Reporting Requirement,Compliance,Laboratory,CDC,Government,OTHER,LAB_REPORT,POLICY_CHANGE,compliance,Medium,Reporting Impact,2026-04-16
13,HHS Telemedicine Documentation Update,Guidelines,Family Medicine,HHS,Government,OTHER,TELE_DOC,POLICY_CHANGE,POLICY_UPDATE,Low,Documentation Impact,2026-04-18
14,Radiology CT Abdomen Prior Authorization Rule,Reimbursement,Radiology,Medicaid,Insurance,CPT,74177,POLICY_CHANGE,PA_REQUIRED,Medium,Claim Delay Risk,2026-04-19
15,Neurology Stroke Imaging Guideline Update,Guidelines,Neurology,CDC,Government,OTHER,STROKE_GUIDE,POLICY_CHANGE,POLICY_UPDATE,Medium,Clinical Impact,2026-04-20
16,Oncology Chemotherapy Reimbursement Decrease,Reimbursement,Oncology,Medicare,Insurance,CPT,96413,POLICY_CHANGE,FEE_DECREASE,High,Revenue Impact,2026-04-21
17,Orthopedic Implant Safety Alert,Medical Safety,Orthopedics,FDA,Government,OTHER,DEVICE_ALERT,SAFETY_ALERT,safety_alert,High,Patient Safety Risk,2026-04-22
18,Gastroenterology Endoscopy Coverage Added,Reimbursement,Gastroenterology,BCBS,Insurance,CPT,43235,POLICY_CHANGE,COVERAGE_ADDED,Low,Billing Expansion,2026-04-23
19,Cardiology Echocardiogram Documentation Update,Compliance,Cardiology,CMS,Government,CPT,93306,POLICY_CHANGE,compliance,Medium,Audit Risk,2026-04-24
20,Emergency Medicine Trauma Coding Update,Guidelines,Emergency Medicine,HHS,Government,ICD,S06.5X,POLICY_CHANGE,POLICY_UPDATE,Medium,Coding Impact,2026-04-25
21,Radiology Mammography Screening Coverage Expanded,Reimbursement,Radiology,BlueCross,Insurance,CPT,77067,POLICY_CHANGE,COVERAGE_ADDED,Low,Billing Expansion,2026-04-26
22,Internal Medicine Diabetes Coding Update,Compliance,Internal Medicine,CMS,Government,ICD,E11.9,POLICY_CHANGE,compliance,Medium,Coding Impact,2026-04-27
23,Laboratory Genetic Testing Coverage Restriction,Reimbursement,Laboratory,Aetna,Insurance,CPT,81211,POLICY_CHANGE,COVERAGE_RESTRICTED,High,Billing Impact,2026-04-28
24,Endocrinology Thyroid Test Fee Decrease,Reimbursement,Endocrinology,Medicaid,Insurance,CPT,84443,POLICY_CHANGE,FEE_DECREASE,Medium,Revenue Impact,2026-04-29
25,Family Medicine Preventive Visit Guideline Update,Guidelines,Family Medicine,HHS,Government,CPT,99396,POLICY_CHANGE,POLICY_UPDATE,Low,Documentation Impact,2026-04-30"""

try:
    # Connect to MongoDB
    client = MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=5000)
    db = client['claimguard']
    collection = db['regulatory_updates']
    
    # Parse CSV
    lines = csv_data.strip().split('\n')
    reader = csv.DictReader(lines)
    
    # Clear existing data
    collection.delete_many({})
    
    # Insert new data
    count = 0
    for row in reader:
        doc = {
            'id': int(row['id']),
            'title': row['title'],
            'category': row['category'],
            'department': row['department'],
            'source_name': row['source_name'],
            'regulatory_body': row['regulatory_body'],
            'code_type': row['code_type'],
            'code': row['code'],
            'policy_change_type': row['policy_change_type'],
            'purpose': row['purpose'],
            'risk_level': row['risk_level'],
            'impact_type': row['impact_type'],
            'effective_date': row['effective_date'],
            'created_at': datetime.now().isoformat()
        }
        collection.insert_one(doc)
        count += 1
    
    print(f"✅ Successfully loaded {count} regulatory updates into MongoDB")
    print(f"   Collection: claimguard.regulatory_updates")
    
except Exception as e:
    print(f"❌ Error: {e}")
