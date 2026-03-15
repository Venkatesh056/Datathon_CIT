"""
Regulatory Analytics - Historical Trending & Performance Metrics
Tracks regulatory update trends over time and provides analytical insights.
"""

from typing import Dict, List, Tuple
from datetime import datetime, timedelta
from db import get_db
from collections import defaultdict


class RegulatoryAnalytics:
    """Analyzes regulatory data for trends and insights"""
    
    @classmethod
    def get_category_timeline(
        cls,
        days: int = 30
    ) -> Dict:
        """
        Get trend of updates by category over time
        
        Returns:
            {
                "category": {
                    "total": int,
                    "daily": {
                        "2026-03-15": 5,
                        ...
                    }
                },
                ...
            }
        """
        db = get_db()
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # Aggregate by date and category
        pipeline = [
            {
                "$match": {
                    "detected_at": {"$gte": cutoff_date}
                }
            },
            {
                "$group": {
                    "_id": {
                        "category": "$category",
                        "date": {
                            "$dateToString": {
                                "format": "%Y-%m-%d",
                                "date": "$detected_at"
                            }
                        }
                    },
                    "count": {"$sum": 1}
                }
            },
            {
                "$sort": {"_id.date": 1}
            }
        ]
        
        data = list(db.policy_changes.aggregate(pipeline))
        
        # Reorganize by category
        result = defaultdict(lambda: {"total": 0, "daily": {}})
        
        categories = [
            "reimbursement_policy",
            "compliance_regulation",
            "medical_safety_update",
            "clinical_guideline_update"
        ]
        
        for cat in categories:
            result[cat] = {"total": 0, "daily": {}}
        
        for item in data:
            category = item["_id"]["category"]
            date = item["_id"]["date"]
            count = item["count"]
            
            result[category]["total"] += count
            result[category]["daily"][date] = count
        
        return dict(result)
    
    @classmethod
    def get_source_activity(cls, days: int = 30) -> Dict:
        """Get activity by regulatory source"""
        db = get_db()
        cutoff_date = datetime.now() - timedelta(days=days)
        
        pipeline = [
            {
                "$match": {
                    "detected_at": {"$gte": cutoff_date}
                }
            },
            {
                "$group": {
                    "_id": "$source_organization",
                    "update_count": {"$sum": 1},
                    "last_update": {"$max": "$detected_at"}
                }
            },
            {
                "$sort": {"update_count": -1}
            }
        ]
        
        sources = list(db.policy_changes.aggregate(pipeline))
        
        return {
            "sources": [
                {
                    "source": s["_id"],
                    "updates": s["update_count"],
                    "last_update": s["last_update"].isoformat() if s["last_update"] else None
                }
                for s in sources
            ],
            "total_sources": len(sources),
            "period_days": days
        }
    
    @classmethod
    def get_department_impact(cls, days: int = 30) -> Dict:
        """Analyze which departments are most impacted by regulatory changes"""
        db = get_db()
        cutoff_date = datetime.now() - timedelta(days=days)
        
        pipeline = [
            {
                "$match": {
                    "detected_at": {"$gte": cutoff_date}
                }
            },
            {
                "$group": {
                    "_id": "$department",
                    "update_count": {"$sum": 1},
                    "categories": {
                        "$push": "$category"
                    }
                }
            },
            {
                "$sort": {"update_count": -1}
            }
        ]
        
        departments = list(db.policy_changes.aggregate(pipeline))
        
        return {
            "departments": [
                {
                    "department": d["_id"],
                    "total_updates": d["update_count"],
                    "categories": d.get("categories", [])
                }
                for d in departments
            ],
            "period_days": days
        }
    
    @classmethod
    def get_severity_distribution(cls, days: int = 30) -> Dict:
        """Get distribution of update severity over time"""
        db = get_db()
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # For medical safety updates with severity levels
        pipeline = [
            {
                "$match": {
                    "detected_at": {"$gte": cutoff_date},
                    "category": "medical_safety_update"
                }
            },
            {
                "$group": {
                    "_id": {
                        "severity": "$severity",
                        "date": {
                            "$dateToString": {
                                "format": "%Y-%m-%d",
                                "date": "$detected_at"
                            }
                        }
                    },
                    "count": {"$sum": 1}
                }
            }
        ]
        
        severity_data = list(db.policy_changes.aggregate(pipeline))
        
        result = {
            "critical": {"total": 0, "daily": {}},
            "serious": {"total": 0, "daily": {}},
            "warning": {"total": 0, "daily": {}},
            "informational": {"total": 0, "daily": {}}
        }
        
        for item in severity_data:
            severity = item["_id"]["severity"]
            date = item["_id"]["date"]
            count = item["count"]
            
            if severity in result:
                result[severity]["total"] += count
                result[severity]["daily"][date] = count
        
        return result
    
    @classmethod
    def get_response_metrics(cls) -> Dict:
        """Get metrics on response times to regulatory updates"""
        db = get_db()
        
        # Get updates that have been analyzed
        analyzed = db.policy_changes.count_documents({
            "compliance_analysis": {"$exists": True}
        })
        
        unanalyzed = db.policy_changes.count_documents({
            "compliance_analysis": {"$exists": False}
        })
        
        # Get average time to analysis
        pipeline = [
            {
                "$match": {
                    "compliance_analysis": {"$exists": True}
                }
            },
            {
                "$project": {
                    "analysis_delay": {
                        "$subtract": ["$analyzed_at", "$detected_at"]
                    }
                }
            }
        ]
        
        analysis_delays = list(db.policy_changes.aggregate(pipeline))
        
        avg_delay_ms = 0
        if analysis_delays:
            avg_delay_ms = sum(d.get("analysis_delay", 0) for d in analysis_delays) / len(analysis_delays)
        
        return {
            "updates_analyzed": analyzed,
            "updates_pending_analysis": unanalyzed,
            "analysis_rate": f"{(analyzed / (analyzed + unanalyzed) * 100) if (analyzed + unanalyzed) > 0 else 0:.1f}%",
            "avg_analysis_delay_seconds": int(avg_delay_ms / 1000) if avg_delay_ms else 0
        }
    
    @classmethod
    def get_compliance_scorecard(cls) -> Dict:
        """
        Generate compliance scorecard showing:
        - # of critical updates
        - % analyzed within SLA
        - Department readiness
        - Alert coverage
        """
        db = get_db()
        
        # Critical compliance updates
        critical_compliance = db.policy_changes.count_documents({
            "category": "compliance_regulation",
            "risk_level": {"$in": ["critical", "high"]}
        })
        
        # Medical safety critical alerts
        critical_safety = db.policy_changes.count_documents({
            "category": "medical_safety_update",
            "severity": {"$in": ["critical", "serious"]}
        })
        
        # Updates with associated actions
        with_actions = db.policy_changes.count_documents({
            "recommended_actions": {"$exists": True, "$ne": []}
        })
        
        total_updates = db.policy_changes.count_documents({})
        
        return {
            "critical_compliance_alerts": critical_compliance,
            "critical_safety_alerts": critical_safety,
            "total_critical": critical_compliance + critical_safety,
            "updates_with_actions": with_actions,
            "action_coverage": f"{(with_actions / total_updates * 100) if total_updates > 0 else 0:.1f}%",
            "total_updates": total_updates
        }
    
    @classmethod
    def get_trending_topics(cls, days: int = 30) -> Dict:
        """
        Identify trending regulatory topics/keywords
        """
        db = get_db()
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # Get all recent updates
        updates = list(db.policy_changes.find(
            {"detected_at": {"$gte": cutoff_date}},
            {"title": 1, "description": 1, "category": 1}
        ))
        
        # Extract keywords
        keyword_counts = defaultdict(int)
        
        keywords_to_track = [
            "prior auth", "documentation", "audit", "compliance",
            "recall", "safety", "alert", "guideline", "coverage",
            "reimbursement", "fee schedule", "step therapy",
            "hipaa", "privacy", "security", "outbreak", "reporting"
        ]
        
        for update in updates:
            text = f"{update.get('title', '')} {update.get('description', '')}".lower()
            for keyword in keywords_to_track:
                if keyword in text:
                    keyword_counts[keyword] += 1
        
        # Sort by frequency
        sorted_keywords = sorted(keyword_counts.items(), key=lambda x: x[1], reverse=True)
        
        return {
            "trending_keywords": [
                {"keyword": kw, "mentions": count}
                for kw, count in sorted_keywords[:15]
            ],
            "period_days": days
        }
    
    @classmethod
    def get_alert_performance(cls) -> Dict:
        """Get notification/alert performance metrics"""
        db = get_db()
        
        total_notifications = db.regulatory_notifications.count_documents({})
        
        # By status
        sent = db.regulatory_notifications.count_documents({"status": "sent"})
        partial = db.regulatory_notifications.count_documents({"status": "partial"})
        failed = db.regulatory_notifications.count_documents({"status": "failed"})
        
        # By channel
        email_notifs = len([n for n in db.regulatory_notifications.find({}).limit(100)
                           if "email" in n.get("channels", [])])
        sms_notifs = len([n for n in db.regulatory_notifications.find({}).limit(100)
                         if "sms" in n.get("channels", [])])
        
        return {
            "total_notifications": total_notifications,
            "status_distribution": {
                "sent": sent,
                "partial": partial,
                "failed": failed
            },
            "success_rate": f"{(sent / total_notifications * 100) if total_notifications > 0 else 0:.1f}%",
            "channels_used": {
                "email": email_notifs,
                "sms": sms_notifs
            }
        }
    
    @classmethod
    def generate_executive_summary(cls, days: int = 30) -> Dict:
        """Generate executive summary of regulatory intelligence"""
        
        return {
            "summary_period": f"Last {days} days",
            "generated_at": datetime.now().isoformat(),
            "category_trends": cls.get_category_timeline(days),
            "source_activity": cls.get_source_activity(days),
            "department_impact": cls.get_department_impact(days),
            "trending_topics": cls.get_trending_topics(days),
            "compliance_scorecard": cls.get_compliance_scorecard(),
            "alert_performance": cls.get_alert_performance(),
            "response_metrics": cls.get_response_metrics()
        }
