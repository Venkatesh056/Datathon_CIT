"""
CPT Code Data Loader
Loads CPT_codes.xlsx into MongoDB for dynamic hybrid search
Supports filtering by: code, company, department, category
Auto-creates indexes for fast querying
"""

import os
import pandas as pd
from openpyxl import load_workbook
from datetime import datetime
from db import get_db


CPT_EXCEL_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    '..', 'dataset', 'CPT_codes.xlsx'
)


class CPTDataLoader:
    """Load and manage CPT codes in MongoDB"""

    @staticmethod
    def load_excel_to_mongo(clear_existing=False):
        """
        Load CPT codes from Excel into MongoDB
        
        Args:
            clear_existing (bool): Clear existing data before loading (default: False)
        
        Returns:
            {'ok': bool, 'inserted': int, 'updated': int, 'error': str}
        """
        try:
            if not os.path.exists(CPT_EXCEL_PATH):
                return {'ok': False, 'error': f'File not found: {CPT_EXCEL_PATH}'}

            # Read Excel file
            df = pd.read_excel(CPT_EXCEL_PATH)
            df = df.fillna('')
            
            db = get_db()
            collection = db.cpt_codes_master

            if clear_existing:
                collection.delete_many({})
                print('[CPT-LOADER] Cleared existing CPT codes')

            # Map Excel columns to database fields
            # Excel columns: 'Procedure Code Category', 'CPT Codes', 'Procedure Code Descriptions', 'Code Status'
            docs = []
            for idx, row in df.iterrows():
                code = str(row.get('CPT Codes', '')).strip()
                if not code:  # Skip empty rows
                    continue
                    
                doc = {
                    'code': f'CPT{code}' if code and not str(code).startswith('CPT') else code,
                    'title': str(row.get('Procedure Code Descriptions', '')).strip()[:200],  # Truncate title
                    'description': str(row.get('Procedure Code Descriptions', '')).strip(),
                    'source_organization': 'CPT Database',  # Default value
                    'department': CPTDataLoader._infer_department(str(row.get('Procedure Code Category', '')).strip()),  # Extract from category
                    'category': str(row.get('Procedure Code Category', '')).strip() or 'Unknown',
                    'effective_date': '2026-03-15',  # Current date
                    'last_updated': '2026-03-15',
                    'loaded_at': datetime.now().isoformat(),
                    'status': str(row.get('Code Status', 'Active')).strip() or 'Active',
                }
                
                # Only add if code is not empty
                if doc['code'] and doc['code'] != 'CPT':
                    docs.append(doc)

            if docs:
                # Delete and reinsert
                collection.delete_many({})
                inserted = collection.insert_many(docs)
                
                # Create indexes for fast searching
                CPTDataLoader._create_indexes(collection)
                
                return {
                    'ok': True,
                    'inserted': len(inserted.inserted_ids),
                    'message': f'Loaded {len(inserted.inserted_ids)} CPT codes from Excel'
                }
            else:
                return {'ok': False, 'error': 'No valid data found in Excel file'}

        except Exception as e:
            return {'ok': False, 'error': str(e)}

    @staticmethod
    def _infer_department(category: str) -> str:
        """Infer department from category"""
        category_lower = category.lower()
        
        # Map common categories to departments
        mappings = {
            'evaluation': 'General',
            'management': 'Internal Medicine',
            'surgery': 'Surgery',
            'orthopedic': 'Orthopedics',
            'cardiac': 'Cardiology',
            'cardio': 'Cardiology',
            'neuro': 'Neurology',
            'lab': 'Laboratory',
            'pathology': 'Laboratory',
            'radiology': 'Radiology',
            'imaging': 'Radiology',
            'gastro': 'Gastroenterology',
            'procedure': 'Procedure',
            'visit': 'General',
            'consult': 'General',
            'exam': 'General',
        }
        
        for key, dept in mappings.items():
            if key in category_lower:
                return dept
        
        return 'General'

    @staticmethod
    def _create_indexes(collection):
        """Create indexes for efficient querying"""
        collection.create_index('code', unique=False)
        collection.create_index('source_organization')
        collection.create_index('department')
        collection.create_index('category')
        collection.create_index('title')
        collection.create_index([('title', 'text'), ('description', 'text')])
        print('[CPT-LOADER] Indexes created: code, source_organization, department, category, title, (title+desc text)')

    @staticmethod
    def search_by_filters(filters: dict):
        """
        Search CPT codes by filters
        
        Args:
            filters: {
                'code': str,
                'company': str,  # source_organization
                'department': str,
                'category': str,
                'keyword': str,  # text search
                'limit': int
            }
        
        Returns:
            List of matching CPT codes
        """
        db = get_db()
        collection = db.cpt_codes_master

        query = {}
        
        if filters.get('code'):
            query['code'] = {'$regex': filters['code'], '$options': 'i'}
        
        if filters.get('company'):
            query['source_organization'] = filters['company']
        
        if filters.get('department'):
            query['department'] = filters['department']
        
        if filters.get('category'):
            query['category'] = filters['category']
        
        # Text search on title + description
        if filters.get('keyword'):
            query['$text'] = {'$search': filters['keyword']}

        limit = min(filters.get('limit', 50), 100)
        
        results = list(collection.find(query).limit(limit))
        return [CPTDataLoader._format_result(doc) for doc in results]

    @staticmethod
    def search_by_code(code: str):
        """Get single CPT code by code"""
        db = get_db()
        doc = db.cpt_codes_master.find_one({'code': code})
        return CPTDataLoader._format_result(doc) if doc else None

    @staticmethod
    def get_all_companies():
        """Get list of all companies in database"""
        db = get_db()
        return db.cpt_codes_master.distinct('source_organization')

    @staticmethod
    def get_all_departments():
        """Get list of all departments"""
        db = get_db()
        return db.cpt_codes_master.distinct('department')

    @staticmethod
    def get_all_categories():
        """Get list of all categories"""
        db = get_db()
        return db.cpt_codes_master.distinct('category')

    @staticmethod
    def get_cpt_count():
        """Get total count of CPT codes in database"""
        db = get_db()
        return db.cpt_codes_master.count_documents({})

    @staticmethod
    def add_scraped_update(code: str, change_details: dict):
        """
        Add a scraped update/change to a CPT code
        
        Args:
            code: CPT code
            change_details: {
                'company': str,
                'field_changed': str,
                'old_value': str,
                'new_value': str,
                'detected_at': datetime,
                'source': 'web_scrape'
            }
        """
        db = get_db()
        
        # Store change in audit log
        change_log = {
            'code': code,
            'company': change_details.get('company'),
            'field_changed': change_details.get('field_changed'),
            'old_value': change_details.get('old_value'),
            'new_value': change_details.get('new_value'),
            'detected_at': change_details.get('detected_at', datetime.now()),
            'source': 'web_scrape',
            'status': 'pending_review',
        }
        
        result = db.cpt_code_changes.insert_one(change_log)
        
        # Update main collection if approved
        db.cpt_codes_master.update_one(
            {'code': code},
            {
                '$set': {
                    'last_web_check': datetime.now().isoformat(),
                    'last_change_detected': datetime.now().isoformat(),
                },
                '$push': {
                    'change_history': change_log
                }
            }
        )
        
        return {'change_id': str(result.inserted_id), 'status': 'logged'}

    @staticmethod
    def _format_result(doc):
        """Format MongoDB document for API response"""
        if not doc:
            return None
        
        return {
            'code': doc.get('code'),
            'title': doc.get('title'),
            'description': doc.get('description'),
            'company': doc.get('source_organization'),
            'department': doc.get('department'),
            'category': doc.get('category'),
            'effective_date': doc.get('effective_date'),
            'last_updated': doc.get('last_updated'),
            'status': doc.get('status'),
            'change_history': doc.get('change_history', []),
        }


# Initialize on import
if __name__ == '__main__':
    result = CPTDataLoader.load_excel_to_mongo(clear_existing=False)
    print(f'[CPT-LOADER] {result}')
    print(f'[CPT-LOADER] Total codes in DB: {CPTDataLoader.get_cpt_count()}')
    print(f'[CPT-LOADER] Companies: {CPTDataLoader.get_all_companies()}')
