"""
Company Website Scraper for CPT/Policy Updates
Monitors company websites for policy changes and updates MongoDB
Supports dynamic configuration of company URLs
Detects changes and logs them with timestamps
"""

import os
import requests
from datetime import datetime
from bs4 import BeautifulSoup
from difflib import SequenceMatcher
from db import get_db
import hashlib


class CompanyScraper:
    """Scrape regulatory updates from company websites"""

    # Company configuration - Can be extended
    COMPANY_SOURCES = {
        'UnitedHealth': {
            'url': 'https://www.unitedhealthgroup.com/news-updates',
            'selectors': ['h2.title', 'div.policy-update', 'a.news-link'],
            'category': 'reimbursement_policy',
        },
        'Aetna': {
            'url': 'https://www.aetna.com/about-us/newsroom.html',
            'selectors': ['h2', 'div.news-item', 'article'],
            'category': 'reimbursement_policy',
        },
        'BCBS': {
            'url': 'https://www.bcbs.com/news',
            'selectors': ['h2', 'div.article', 'p.summary'],
            'category': 'reimbursement_policy',
        },
        'CMS': {
            'url': 'https://www.cms.gov/newsroom',
            'selectors': ['h2', 'li.news-item', 'article'],
            'category': 'compliance',
        },
        'FDA': {
            'url': 'https://www.fda.gov/news-events/fda-newsroom',
            'selectors': ['h2', 'a.news-link', 'div.news-item'],
            'category': 'safety_alert',
        },
        'CDC': {
            'url': 'https://www.cdc.gov/newsroom',
            'selectors': ['h2', 'li.press-release', 'article'],
            'category': 'compliance',
        },
    }

    @staticmethod
    def scrape_company(company_name: str, timeout=10):
        """
        Scrape a specific company's website
        
        Args:
            company_name: Name of company (UnitedHealth, Aetna, etc.)
            timeout: Request timeout in seconds
            
        Returns:
            {'ok': bool, 'items': list, 'error': str}
        """
        if company_name not in CompanyScraper.COMPANY_SOURCES:
            return {'ok': False, 'error': f'Company not configured: {company_name}'}

        config = CompanyScraper.COMPANY_SOURCES[company_name]
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(config['url'], headers=headers, timeout=timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            items = []
            
            # Extract updates using configured selectors
            for selector in config['selectors']:
                elements = soup.select(selector)
                for elem in elements[:5]:  # Limit to 5 items per selector
                    text = elem.get_text(strip=True)
                    if len(text) > 20:
                        items.append({
                            'title': text[:100],
                            'content': text,
                            'scraped_at': datetime.now().isoformat(),
                            'source_url': config['url'],
                        })
            
            # Deduplicate by content hash
            seen = set()
            unique_items = []
            for item in items:
                h = hashlib.md5(item['content'].encode()).hexdigest()
                if h not in seen:
                    seen.add(h)
                    unique_items.append(item)
            
            return {
                'ok': True,
                'company': company_name,
                'items': unique_items,
                'count': len(unique_items),
                'source_url': config['url'],
            }
            
        except requests.exceptions.Timeout:
            return {'ok': False, 'error': f'Timeout scraping {company_name}'}
        except requests.exceptions.ConnectionError:
            return {'ok': False, 'error': f'Connection error for {company_name}'}
        except Exception as e:
            return {'ok': False, 'error': str(e)}

    @staticmethod
    def scrape_all_companies():
        """Scrape all configured companies"""
        results = []
        for company in CompanyScraper.COMPANY_SOURCES.keys():
            result = CompanyScraper.scrape_company(company)
            results.append(result)
        
        total_items = sum(r.get('count', 0) for r in results if r.get('ok'))
        return {
            'ok': True,
            'total_items': total_items,
            'companies_scraped': len([r for r in results if r.get('ok')]),
            'results': results,
        }

    @staticmethod
    def detect_changes(company: str, scraped_items: list):
        """
        Detect changes between scraped items and database
        
        Args:
            company: Company name
            scraped_items: List of newly scraped items
            
        Returns:
            {'changes': [list], 'new_items': [list]}
        """
        db = get_db()
        changes = []
        new_items = []
        
        existing_items = list(db.cpt_code_scrapes.find({
            'source_organization': company,
            'last_check': {'$gte': datetime.now().isoformat()[:10]}  # Last 24h
        }))
        
        for scraped in scraped_items:
            # Check if similar item exists
            match_found = False
            for existing in existing_items:
                similarity = SequenceMatcher(
                    None, 
                    scraped.get('content', ''),
                    existing.get('content', '')
                ).ratio()
                
                if similarity > 0.8:  # 80% match threshold
                    match_found = True
                    break
            
            if not match_found:
                new_items.append(scraped)
                changes.append({
                    'company': company,
                    'type': 'new_update',
                    'title': scraped.get('title'),
                    'content': scraped.get('content'),
                    'detected_at': datetime.now().isoformat(),
                })
        
        return {'changes': changes, 'new_items': new_items, 'total': len(new_items)}

    @staticmethod
    def store_scrape_result(company: str, items: list, changes: list):
        """Store scrape results and changes in MongoDB"""
        db = get_db()
        
        # Store scraped items
        for item in items:
            db.cpt_code_scrapes.insert_one({
                'source_organization': company,
                'title': item.get('title'),
                'content': item.get('content'),
                'source_url': item.get('source_url'),
                'scraped_at': item.get('scraped_at'),
                'last_check': datetime.now().isoformat(),
            })
        
        # Store detected changes
        for change in changes:
            db.cpt_code_changes.insert_one({
                **change,
                'status': 'detected_from_web',
                'notification_sent': False,
            })
        
        return {
            'stored_items': len(items),
            'logged_changes': len(changes),
        }

    @staticmethod
    def add_company(company_name: str, url: str, selectors: list, category: str = 'reimbursement_policy'):
        """
        Add a new company to scraping configuration
        
        Args:
            company_name: Name of company
            url: Website URL to scrape
            selectors: CSS selectors to extract data
            category: Category (reimbursement_policy, compliance, safety_alert, etc.)
        """
        CompanyScraper.COMPANY_SOURCES[company_name] = {
            'url': url,
            'selectors': selectors,
            'category': category,
        }
        
        # Persist to database
        db = get_db()
        db.company_scraper_config.update_one(
            {'company': company_name},
            {'$set': {
                'url': url,
                'selectors': selectors,
                'category': category,
                'added_at': datetime.now().isoformat(),
            }},
            upsert=True
        )
        
        return {'ok': True, 'company': company_name, 'status': 'added'}

    @staticmethod
    def get_configured_companies():
        """Get list of all configured companies"""
        return list(CompanyScraper.COMPANY_SOURCES.keys())

    @staticmethod
    def get_recent_changes(company: str = None, limit: int = 20):
        """Get recent detected changes"""
        db = get_db()
        
        query = {'status': 'detected_from_web'}
        if company:
            query['company'] = company
        
        results = list(
            db.cpt_code_changes.find(query)
            .sort('detected_at', -1)
            .limit(limit)
        )
        
        return [CompanyScraper._format_change(doc) for doc in results]

    @staticmethod
    def _format_change(doc):
        """Format change document"""
        return {
            'company': doc.get('company'),
            'type': doc.get('type'),
            'title': doc.get('title'),
            'content': doc.get('content'),
            'detected_at': doc.get('detected_at'),
            'status': doc.get('status'),
        }
