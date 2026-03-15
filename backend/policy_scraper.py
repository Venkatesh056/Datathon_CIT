"""
Policy Web Scraper using Playwright
Performs live scraping of healthcare policy webpages
Handles JavaScript-heavy sites with network waiting
"""

import os
import asyncio
from datetime import datetime
from pathlib import Path
import logging
from typing import Dict, Optional

try:
    from playwright.async_api import async_playwright
except ImportError:
    print('[SCRAPER] Installing playwright...')
    os.system('pip install playwright')
    from playwright.async_api import async_playwright

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('[POLICY-SCRAPER]')

POLICIES_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    '..', 'database', 'policies'
)
os.makedirs(POLICIES_DIR, exist_ok=True)


class PolicyScraper:
    """Scrape healthcare policy webpages using Playwright"""

    @staticmethod
    async def scrape_policy(url: str, source_name: str, timeout: int = 30000) -> Dict:
        """
        Scrape a policy webpage using Playwright
        
        Args:
            url: Full URL of the policy page
            source_name: Name of the policy source (e.g., 'BCBS', 'UnitedHealth')
            timeout: Page load timeout in milliseconds
            
        Returns:
            {
                'ok': bool,
                'source': str,
                'url': str,
                'html': str,
                'title': str,
                'file_path': str,
                'timestamp': str,
                'error': str (if failed)
            }
        """
        try:
            logger.info(f'Starting scrape: {source_name} - {url}')
            
            async with async_playwright() as p:
                # Launch headless Chromium
                browser = await p.chromium.launch(headless=True)
                
                try:
                    context = await browser.new_context(
                        user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                    )
                    page = await context.new_page()
                    
                    try:
                        # Navigate to URL with simpler wait strategy
                        logger.info(f'Navigating to {url}...')
                        await page.goto(url, wait_until='domcontentloaded', timeout=timeout)
                        
                        # Wait for content to load
                        await page.wait_for_timeout(2000)  # Additional 2s for JS execution
                        
                        # Get page title
                        title = await page.title()
                        
                        # Capture full page HTML
                        html = await page.content()
                        
                        # Validate HTML
                        if not html:
                            logger.error(f'Page content is empty for {source_name}')
                            return {
                                'ok': False,
                                'source': source_name,
                                'url': url,
                                'error': 'Page content is empty - page may not have loaded properly'
                            }
                        
                        # Generate filename
                        timestamp = datetime.now().isoformat()
                        filename = f"{source_name.lower().replace(' ', '_')}_latest.html"
                        file_path = os.path.join(POLICIES_DIR, filename)
                        
                        # Save HTML file
                        with open(file_path, 'w', encoding='utf-8') as f:
                            f.write(html)
                        
                        logger.info(f'Successfully scraped: {source_name}')
                        logger.info(f'Saved to: {file_path}')
                        
                        return {
                            'ok': True,
                            'source': source_name,
                            'url': url,
                            'html': html,
                            'title': title,
                            'file_path': file_path,
                            'timestamp': timestamp,
                            'size_bytes': len(html),
                        }
                        
                    except asyncio.TimeoutError:
                        logger.error(f'Timeout loading {url}')
                        return {
                            'ok': False,
                            'source': source_name,
                            'url': url,
                            'error': 'Timeout: Page did not load within 30 seconds'
                        }
                    except Exception as e:
                        logger.error(f'Error during scraping: {str(e)}')
                        return {
                            'ok': False,
                            'source': source_name,
                            'url': url,
                            'error': str(e)
                        }
                    finally:
                        await page.close()
                        await context.close()
                finally:
                    await browser.close()
                    
        except Exception as e:
            logger.error(f'Browser initialization error: {str(e)}')
            return {
                'ok': False,
                'source': source_name,
                'url': url,
                'error': f'Browser error: {str(e)}'
            }

    @staticmethod
    def get_previous_version(source_name: str) -> Optional[str]:
        """Get previous scrape of a source (for comparison)"""
        filename = f"{source_name.lower().replace(' ', '_')}_latest.html"
        file_path = os.path.join(POLICIES_DIR, filename)
        
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        return None

    @staticmethod
    async def scrape_and_compare(url: str, source_name: str) -> Dict:
        """
        Scrape policy and get diff with previous version
        
        Returns:
            {
                'ok': bool,
                'source': str,
                'new_html': str,
                'old_html': str or None,
                'has_changes': bool,
                'change_summary': str,
                ...other fields from scrape_policy
            }
        """
        # Get previous version before scraping
        old_html = PolicyScraper.get_previous_version(source_name)
        
        # Scrape new version
        result = await PolicyScraper.scrape_policy(url, source_name)
        
        if not result.get('ok'):
            return result
        
        # Compare versions
        from difflib import unified_diff
        
        if old_html:
            # Split into lines for comparison
            old_lines = old_html.splitlines()
            new_lines = result['html'].splitlines()
            
            # Generate diff
            diff = list(unified_diff(old_lines, new_lines, lineterm=''))
            
            has_changes = len(diff) > 0
            change_count = sum(1 for line in diff if line.startswith('+') or line.startswith('-'))
            
            result['old_html'] = old_html
            result['has_changes'] = has_changes
            result['change_count'] = change_count
            result['change_summary'] = f'{change_count} lines changed' if has_changes else 'No changes detected'
            
            if has_changes:
                logger.warning(f'Changes detected in {source_name}: {change_count} lines')
            else:
                logger.info(f'No changes detected in {source_name}')
        else:
            result['old_html'] = None
            result['has_changes'] = True  # First scrape = new content
            result['change_count'] = len(result['html'].splitlines())
            result['change_summary'] = 'First scrape - new content'
            logger.info(f'First scrape for {source_name}')
        
        return result


# Async wrapper for synchronous code
def scrape_policy_sync(url: str, source_name: str) -> Dict:
    """Synchronous wrapper for async scraper"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(
        PolicyScraper.scrape_policy(url, source_name)
    )


def scrape_and_compare_sync(url: str, source_name: str) -> Dict:
    """Synchronous wrapper for async scraper with comparison"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(
        PolicyScraper.scrape_and_compare(url, source_name)
    )


if __name__ == '__main__':
    # Test
    result = scrape_policy_sync(
        'https://www.unitedhealthgroup.com/news-updates',
        'UnitedHealth'
    )
    print(result)
