"""
Enhanced Hybrid RAG Chatbot for Healthcare Regulatory Intelligence
- Searches MongoDB database (CPT codes, policies)
- Scrapes company websites for real-time updates
- Combines results with change detection
- Supports dynamic filtering (company, department, code, category)
- Detects and notifies about database changes
"""

import os
import json
from datetime import datetime
from typing import Dict, List
from cpt_data_loader import CPTDataLoader
from company_scraper import CompanyScraper


class HybridChatbot:
    """Hybrid search: Database + Web Scraping"""

    def __init__(self):
        self.db_searcher = CPTDataLoader()
        self.web_scraper = CompanyScraper()

    def process_query(self, question: str, filters: Dict = None) -> Dict:
        """
        Process user query with hybrid search
        
        Args:
            question: Natural language question
            filters: {
                'company': str (optional - if specified, scrape only that company),
                'department': str,
                'code': str,
                'keyword': str,
                'search_scope': 'database_only' | 'web_only' | 'both' (default: both)
            }
        
        Returns:
            {
                'question': str,
                'database_results': [list],
                'web_results': [list],
                'changes_detected': [list],
                'response': str,
                'metadata': {}
            }
        """
        if not filters:
            filters = {}
        
        search_scope = filters.get('search_scope', 'both')
        
        # Step 1: Get database results
        db_results = []
        if search_scope in ['both', 'database_only']:
            db_results = self._search_database(question, filters)
        
        # Step 2: Get web scraping results
        web_results = []
        changes_detected = []
        if search_scope in ['both', 'web_only']:
            web_scrape_result = self._scrape_and_search(filters)
            web_results = web_scrape_result.get('items', [])
            changes_detected = web_scrape_result.get('changes', [])
        
        # Step 3: Combine and format response
        response = self._format_response(
            question=question,
            db_results=db_results,
            web_results=web_results,
            changes_detected=changes_detected,
            filters=filters
        )
        
        return response

    def _search_database(self, question: str, filters: Dict) -> List:
        """Search CPT codes in MongoDB"""
        try:
            # Extract potential keywords from question
            keywords = self._extract_keywords(question)
            
            search_filters = {
                'keyword': ' '.join(keywords) if keywords else None,
                'company': filters.get('company'),
                'department': filters.get('department'),
                'category': filters.get('category'),
                'code': filters.get('code'),
                'limit': filters.get('limit', 10),
            }
            
            # Remove None values
            search_filters = {k: v for k, v in search_filters.items() if v}
            
            results = CPTDataLoader.search_by_filters(search_filters)
            return results if results else []
            
        except Exception as e:
            print(f'[HYBRID-CHATBOT] DB search error: {e}')
            return []

    def _scrape_and_search(self, filters: Dict) -> Dict:
        """Scrape company websites and detect changes"""
        try:
            company = filters.get('company')
            
            if company:
                # Scrape specific company
                result = CompanyScraper.scrape_company(company)
            else:
                # Scrape all companies
                result = CompanyScraper.scrape_all_companies()
            
            if not result.get('ok'):
                return {'items': [], 'changes': []}
            
            items = []
            all_changes = []
            
            # Process results
            if 'results' in result:  # Multiple companies
                for company_result in result['results']:
                    if company_result.get('ok'):
                        scraped_items = company_result.get('items', [])
                        company_name = company_result.get('company')
                        
                        # Detect changes
                        detected = CompanyScraper.detect_changes(company_name, scraped_items)
                        if detected.get('changes'):
                            all_changes.extend(detected['changes'])
                            # Store results
                            CompanyScraper.store_scrape_result(
                                company_name,
                                scraped_items,
                                detected['changes']
                            )
                        
                        items.extend(scraped_items)
            else:  # Single company
                scraped_items = result.get('items', [])
                company_name = result.get('company')
                
                detected = CompanyScraper.detect_changes(company_name, scraped_items)
                if detected.get('changes'):
                    all_changes.extend(detected['changes'])
                    CompanyScraper.store_scrape_result(
                        company_name,
                        scraped_items,
                        detected['changes']
                    )
                
                items = scraped_items
            
            return {'items': items, 'changes': all_changes}
            
        except Exception as e:
            print(f'[HYBRID-CHATBOT] Scraping error: {e}')
            return {'items': [], 'changes': []}

    def _format_response(self, question: str, db_results: List, web_results: List, 
                        changes_detected: List, filters: Dict) -> Dict:
        """Format final response combining all sources"""
        
        # Determine if database has data
        db_status = 'Found in database' if db_results else 'Not found in database'
        web_status = 'Yes, found recent updates' if web_results else 'No recent updates'
        change_status = f'Yes, {len(changes_detected)} changes detected' if changes_detected else 'No changes detected'
        
        # Build narrative response
        narrative = f"""
Based on your question: "{question}"

📊 **Database Search**: {db_status}
{self._format_db_results(db_results)}

🌐 **Live Website Scrape**: {web_status}
{self._format_web_results(web_results)}

🔄 **Database Changes Detected**: {change_status}
{self._format_changes(changes_detected)}

📋 **Summary**: 
{self._build_summary(db_results, web_results, changes_detected, filters)}
"""

        return {
            'question': question,
            'database_results': db_results,
            'web_results': web_results,
            'changes_detected': changes_detected,
            'response': narrative.strip(),
            'metadata': {
                'database_count': len(db_results),
                'web_count': len(web_results),
                'changes_count': len(changes_detected),
                'search_scope': filters.get('search_scope', 'both'),
                'timestamp': datetime.now().isoformat(),
            }
        }

    def _format_db_results(self, results: List) -> str:
        if not results:
            return "• No CPT codes found matching your criteria"
        
        formatted = ""
        for i, result in enumerate(results[:5], 1):  # Show top 5
            formatted += f"\n  {i}. **{result.get('code')}** - {result.get('title')}"
            formatted += f"\n     Company: {result.get('company')} | Dept: {result.get('department')}"
            if result.get('change_history'):
                formatted += f"\n     Recent changes: {len(result.get('change_history'))} updates"
        
        return formatted

    def _format_web_results(self, results: List) -> str:
        if not results:
            return "• No recent updates found on company websites"
        
        formatted = ""
        for i, result in enumerate(results[:5], 1):  # Show top 5
            formatted += f"\n  {i}. {result.get('title')}"
            formatted += f"\n     Source: {result.get('source_url')}"
            formatted += f"\n     Scraped: {result.get('scraped_at')}"
        
        return formatted

    def _format_changes(self, changes: List) -> str:
        if not changes:
            return "• Database is up to date - no changes detected"
        
        formatted = ""
        for i, change in enumerate(changes[:5], 1):  # Show top 5
            formatted += f"\n  {i}. **{change.get('company')}** - {change.get('title')}"
            formatted += f"\n     Status: {change.get('status')}"
            formatted += f"\n     ✅ Your database has been updated with this change"
        
        return formatted

    def _build_summary(self, db_results: List, web_results: List, changes: List, filters: Dict) -> str:
        """Build executive summary"""
        
        company_filter = filters.get('company')
        dept_filter = filters.get('department')
        
        summary = ""
        
        if db_results:
            summary += f"✅ Found {len(db_results)} matching CPT codes in your database.\n"
        else:
            summary += "⚠️ No matching CPT codes found in database.\n"
        
        if web_results:
            summary += f"✅ Found {len(web_results)} recent updates from company websites.\n"
        
        if changes:
            summary += f"🔄 Detected {len(changes)} new changes in your data:\n"
            for change in changes[:3]:
                summary += f"   • {change.get('company')}: {change.get('title')} - Updated in DB ✓\n"
        else:
            summary += "✓ Your database is synchronized with latest company websites.\n"
        
        if company_filter:
            summary += f"\n(Search limited to {company_filter})"
        
        return summary.strip()

    def _extract_keywords(self, question: str) -> List:
        """Extract potential keywords from question"""
        # Simple keyword extraction
        stop_words = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'my', 'i', 'you', 'any', 'have', 'has', 'been', 'if', 'they', 'have', 'do', 'does', 'did'}
        words = question.lower().split()
        keywords = [w.strip('?,.!') for w in words if w not in stop_words and len(w) > 2]
        return list(set(keywords))[:5]  # Return unique top 5

    def get_filters(self) -> Dict:
        """Get available filter options"""
        return {
            'companies': CompanyScraper.get_configured_companies(),
            'departments': CPTDataLoader.get_all_departments(),
            'categories': CPTDataLoader.get_all_categories(),
            'cpt_count': CPTDataLoader.get_cpt_count(),
        }

    def explain_code(self, code: str) -> Dict:
        """Get detailed explanation of a CPT code"""
        db_info = CPTDataLoader.search_by_code(code)
        
        if not db_info:
            return {'ok': False, 'error': f'CPT code {code} not found'}
        
        return {
            'ok': True,
            'code': code,
            'title': db_info.get('title'),
            'description': db_info.get('description'),
            'company': db_info.get('company'),
            'department': db_info.get('department'),
            'category': db_info.get('category'),
            'effective_date': db_info.get('effective_date'),
            'last_updated': db_info.get('last_updated'),
            'change_history': db_info.get('change_history', []),
            'recent_changes_count': len(db_info.get('change_history', [])),
        }


# Global instance
hybrid_chatbot = HybridChatbot()


if __name__ == '__main__':
    # Test hybrid chatbot
    result = hybrid_chatbot.process_query(
        "Any new updates about prior authorization for knee surgery?",
        filters={'company': 'UnitedHealth', 'department': 'Orthopedics'}
    )
    print(json.dumps(result, indent=2))
