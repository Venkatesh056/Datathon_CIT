"""
Policy Change Detection
Detects changes between scraped policy versions
Extracts changed sections using HTML diffing
"""

import os
import logging
from typing import Dict, List, Optional
from difflib import SequenceMatcher
from datetime import datetime
import json
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('[CHANGE-DETECTOR]')


class ChangeDetector:
    """Detect and extract changes from policy HTML"""

    @staticmethod
    def extract_text_from_html(html: str) -> str:
        """Extract clean text from HTML"""
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Remove script and style elements
            for script in soup(['script', 'style']):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            
            # Clean whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            return text
        except Exception as e:
            logger.error(f'Error extracting text from HTML: {e}')
            return html

    @staticmethod
    def detect_changes(old_html: str, new_html: str, source: str) -> Dict:
        """
        Detect changes between two HTML versions
        
        Returns:
            {
                'source': str,
                'has_changes': bool,
                'change_sections': [
                    {
                        'type': 'added' | 'removed' | 'modified',
                        'content': str,
                        'confidence': float (0-1)
                    }
                ],
                'changed_text': str,
                'summary': str,
                'timestamp': str
            }
        """
        logger.info(f'Detecting changes in {source}')
        
        # Extract text from both versions
        old_text = ChangeDetector.extract_text_from_html(old_html)
        new_text = ChangeDetector.extract_text_from_html(new_html)
        
        # Check if content changed
        similarity = SequenceMatcher(None, old_text, new_text).ratio()
        has_changes = similarity < 0.95  # 95% threshold
        
        logger.info(f'Similarity score: {similarity:.2%}')
        
        # Extract changed sections
        change_sections = []
        changed_text = ""
        
        if has_changes:
            # Split into sentences for granular comparison
            old_sentences = ChangeDetector._split_sentences(old_text)
            new_sentences = ChangeDetector._split_sentences(new_text)
            
            # Find added sentences
            for sent in new_sentences:
                found = any(SequenceMatcher(None, sent, old).ratio() > 0.8 for old in old_sentences)
                if not found and len(sent) > 20:  # Only significant changes
                    change_sections.append({
                        'type': 'added',
                        'content': sent[:200],  # Limit length
                        'confidence': 0.9
                    })
                    changed_text += f"\n[ADDED] {sent}"
            
            # Find removed sentences
            for sent in old_sentences:
                found = any(SequenceMatcher(None, sent, new).ratio() > 0.8 for new in new_sentences)
                if not found and len(sent) > 20:
                    change_sections.append({
                        'type': 'removed',
                        'content': sent[:200],
                        'confidence': 0.9
                    })
                    changed_text += f"\n[REMOVED] {sent}"
            
            logger.warning(f'Found {len(change_sections)} change sections in {source}')
        else:
            logger.info(f'No significant changes detected in {source}')
            changed_text = "No changes detected"
        
        return {
            'source': source,
            'has_changes': has_changes,
            'similarity_score': similarity,
            'change_sections': change_sections[:10],  # Top 10 changes
            'changed_text': changed_text,
            'total_changes': len(change_sections),
            'summary': f'{len(change_sections)} changes detected' if has_changes else 'No changes',
            'timestamp': datetime.now().isoformat()
        }

    @staticmethod
    def _split_sentences(text: str) -> List[str]:
        """Split text into sentences"""
        # Simple sentence splitting on common punctuation
        sentences = []
        current = ""
        
        for char in text:
            current += char
            if char in '.!?' and len(current) > 20:
                sentences.append(current.strip())
                current = ""
        
        if current.strip():
            sentences.append(current.strip())
        
        return [s for s in sentences if len(s) > 20]

    @staticmethod
    def save_change_report(change_result: Dict, source: str) -> str:
        """Save change detection report to file"""
        report_dir = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            '..', 'database', 'change_reports'
        )
        os.makedirs(report_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{source.lower().replace(' ', '_')}_{timestamp}_changes.json"
        file_path = os.path.join(report_dir, filename)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(change_result, f, indent=2)
        
        logger.info(f'Change report saved: {file_path}')
        return file_path


if __name__ == '__main__':
    # Test
    result = ChangeDetector.detect_changes(
        "<html><body>Version 1</body></html>",
        "<html><body>Version 1 with changes</body></html>",
        "Test Source"
    )
    print(result)
