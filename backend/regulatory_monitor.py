"""
Regulatory Monitor - Live Portal Scanning & Change Detection
Monitors regulatory sources for new updates and tracks changes over time.
Integrates with scanner.py framework.
"""

from typing import Dict, List, Optional
from datetime import datetime, timedelta
import hashlib
from db import get_db
from regulation_manager import RegulationSourceManager, RegulationCategory
from update_classifier import RegulatoryUpdateClassifier


class RegulatoryMonitor:
    """Monitors regulatory sources for new updates"""
    
    @staticmethod
    def hash_content(content: str) -> str:
        """Generate hash of content for change detection"""
        return hashlib.md5(content.encode()).hexdigest()
    
    @classmethod
    def check_source_for_updates(cls, source_id: str) -> Dict:
        """
        Check a single regulatory source for new updates.
        In production, this would scrape the actual source.
        For now, it's ready to integrate with live portal scraping.
        
        Returns:
            {
                "source_id": str,
                "updates_found": int,
                "new_updates": List[Dict],
                "last_checked": str,
                "next_check": str
            }
        """
        db = get_db()
        source = RegulationSourceManager.SOURCES.get(source_id)
        
        if not source:
            return {"error": f"Source {source_id} not found"}
        
        # In production: Call actual portal scraping here
        # Example: updates = scrape_regulatory_portal(source.url)
        # For now, this is the integration point
        
        updates_found = []
        
        # Check for existing monitoring record
        monitor_record = db.regulatory_monitor.find_one(
            {"source_id": source_id},
            sort=[("last_checked", -1)]
        )
        
        last_hash = monitor_record.get("content_hash") if monitor_record else None
        
        # TODO: In production, fetch actual updates from source
        # Example integration point:
        # try:
        #     updates = fetch_from_url(source.url)
        #     for update in updates:
        #         content_hash = cls.hash_content(str(update))
        #         if not last_hash or content_hash != last_hash:
        #             updates_found.append(update)
        # except Exception as e:
        #     return {"error": f"Failed to check {source_id}: {str(e)}"}
        
        now = datetime.now()
        next_check = now + timedelta(minutes=source.check_interval_minutes)
        
        # Record this check
        db.regulatory_monitor.insert_one({
            "source_id": source_id,
            "source_name": source.name,
            "updates_found": len(updates_found),
            "new_updates": updates_found,
            "content_hash": cls.hash_content(""),  # Would be actual content hash
            "last_checked": now,
            "next_check": next_check,
            "status": "success" if updates_found else "no_changes"
        })
        
        return {
            "source_id": source_id,
            "source_name": source.name,
            "updates_found": len(updates_found),
            "new_updates": updates_found,
            "last_checked": now.isoformat(),
            "next_check": next_check.isoformat(),
            "check_interval_minutes": source.check_interval_minutes
        }
    
    @classmethod
    def check_all_sources(cls) -> Dict:
        """Check all active regulatory sources"""
        db = get_db()
        results = {
            "total_sources": 0,
            "sources_checked": 0,
            "updates_found": 0,
            "check_results": [],
            "checked_at": datetime.now().isoformat()
        }
        
        active_sources = RegulationSourceManager.get_active_sources()
        results["total_sources"] = len(active_sources)
        
        for source in active_sources:
            result = cls.check_source_for_updates(source["source_id"])
            if "error" not in result:
                results["sources_checked"] += 1
                results["updates_found"] += result.get("updates_found", 0)
                results["check_results"].append(result)
        
        # Record batch check
        db.regulatory_monitor_batch.insert_one({
            "checked_at": datetime.now(),
            "total_sources": results["total_sources"],
            "sources_checked": results["sources_checked"],
            "updates_found": results["updates_found"],
            "results": results["check_results"]
        })
        
        return results
    
    @classmethod
    def get_monitoring_history(cls, source_id: str = None, limit: int = 50) -> List[Dict]:
        """Get monitoring history for a source or all sources"""
        db = get_db()
        query = {}
        if source_id:
            query["source_id"] = source_id
        
        history = list(
            db.regulatory_monitor.find(query)
            .sort("last_checked", -1)
            .limit(limit)
        )
        
        # Convert ObjectIds to strings
        for record in history:
            record["_id"] = str(record["_id"])
        
        return history
    
    @classmethod
    def get_sources_needing_check(cls) -> List[Dict]:
        """Get sources that are due for checking based on interval"""
        db = get_db()
        now = datetime.now()
        
        # Get latest check for each source
        due_sources = []
        for source in RegulationSourceManager.get_active_sources():
            source_id = source["source_id"]
            
            last_check = db.regulatory_monitor.find_one(
                {"source_id": source_id},
                sort=[("last_checked", -1)]
            )
            
            if not last_check:
                # Never checked before
                due_sources.append({
                    **source,
                    "reason": "Never checked before",
                    "overdue_minutes": "infinity"
                })
            else:
                next_check = last_check.get("next_check", last_check.get("last_checked"))
                if isinstance(next_check, str):
                    next_check = datetime.fromisoformat(next_check)
                
                if next_check <= now:
                    overdue = (now - next_check).total_seconds() / 60
                    due_sources.append({
                        **source,
                        "reason": "Check interval exceeded",
                        "last_checked": last_check.get("last_checked"),
                        "overdue_minutes": int(overdue)
                    })
        
        return due_sources
    
    @classmethod
    def schedule_update(cls, source_id: str, priority: str = "normal") -> Dict:
        """
        Schedule an immediate source check (for manual triggering)
        """
        db = get_db()
        
        db.regulatory_monitor_queue.insert_one({
            "source_id": source_id,
            "priority": priority,  # "critical", "high", "normal"
            "scheduled_at": datetime.now(),
            "status": "pending"
        })
        
        return {
            "source_id": source_id,
            "scheduled": True,
            "priority": priority
        }
    
    @classmethod
    def get_monitoring_stats(cls) -> Dict:
        """Get overall monitoring statistics"""
        db = get_db()
        
        # Overall statistics
        total_checks = db.regulatory_monitor.count_documents({})
        total_updates = db.regulatory_monitor.aggregate([
            {
                "$group": {
                    "_id": None,
                    "total_updates": {"$sum": "$updates_found"}
                }
            }
        ])
        update_count = list(total_updates)[0]["total_updates"] if list(db.regulatory_monitor.aggregate([{"$group": {"_id": None, "total_updates": {"$sum": "$updates_found"}}}])) else 0
        
        # Recent batch stats
        batch_24h = db.regulatory_monitor_batch.count_documents({
            "checked_at": {"$gte": datetime.now() - timedelta(days=1)}
        })
        
        # Per-source stats
        source_stats = list(db.regulatory_monitor.aggregate([
            {
                "$group": {
                    "_id": "$source_name",
                    "checks": {"$sum": 1},
                    "total_updates": {"$sum": "$updates_found"},
                    "last_checked": {"$max": "$last_checked"}
                }
            },
            {"$sort": {"total_updates": -1}}
        ]))
        
        return {
            "total_checks": total_checks,
            "total_updates_found": update_count,
            "batch_checks_24h": batch_24h,
            "per_source_stats": source_stats,
            "sources_due_for_check": len(cls.get_sources_needing_check())
        }
