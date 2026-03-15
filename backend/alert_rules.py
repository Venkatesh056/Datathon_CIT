"""
Alert Rules Engine - Department-Specific Alert Configuration
Allows custom alert rules per department based on regulatory update type and severity.
"""

from typing import Dict, List, Optional
from datetime import datetime
from db import get_db


class AlertRule:
    """Represents a single alert rule"""
    
    def __init__(
        self,
        name: str,
        department: str,
        update_type: str,  # all, reimbursement_policy, compliance_regulation, medical_safety_update, clinical_guideline_update
        severity_threshold: str,  # critical, serious, warning, informational
        channels: List[str],  # email, sms, dashboard, webhook
        recipients: List[str],  # email addresses or phone numbers
        enabled: bool = True,
        description: str = ""
    ):
        self.name = name
        self.department = department
        self.update_type = update_type
        self.severity_threshold = severity_threshold
        self.channels = channels
        self.recipients = recipients
        self.enabled = enabled
        self.description = description
        self.created_at = datetime.now()
        self.updated_at = datetime.now()
    
    def to_dict(self):
        return {
            "name": self.name,
            "department": self.department,
            "update_type": self.update_type,
            "severity_threshold": self.severity_threshold,
            "channels": self.channels,
            "recipients": self.recipients,
            "enabled": self.enabled,
            "description": self.description,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }


class AlertRulesEngine:
    """Manages custom alert rules for departments"""
    
    # Severity hierarchy for rule matching
    SEVERITY_HIERARCHY = {
        "critical": 4,
        "serious": 3,
        "warning": 2,
        "informational": 1,
        "low": 0
    }
    
    @classmethod
    def create_rule(
        cls,
        name: str,
        department: str,
        update_type: str,
        severity_threshold: str,
        channels: List[str],
        recipients: List[str],
        description: str = ""
    ) -> Dict:
        """Create a new alert rule for a department"""
        db = get_db()
        
        rule = {
            "name": name,
            "department": department,
            "update_type": update_type,
            "severity_threshold": severity_threshold,
            "channels": channels,
            "recipients": recipients,
            "description": description,
            "enabled": True,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }
        
        result = db.regulatory_alert_rules.insert_one(rule)
        
        return {
            "rule_id": str(result.inserted_id),
            "status": "created",
            "rule": rule
        }
    
    @classmethod
    def get_rules_by_department(cls, department: str) -> List[Dict]:
        """Get all active rules for a department"""
        db = get_db()
        
        rules = list(db.regulatory_alert_rules.find({
            "department": department,
            "enabled": True
        }))
        
        for rule in rules:
            rule["_id"] = str(rule["_id"])
        
        return rules
    
    @classmethod
    def get_all_rules(cls) -> List[Dict]:
        """Get all alert rules"""
        db = get_db()
        
        rules = list(db.regulatory_alert_rules.find({}))
        
        for rule in rules:
            rule["_id"] = str(rule["_id"])
        
        return rules
    
    @classmethod
    def update_rule(cls, rule_id: str, updates: Dict) -> Dict:
        """Update an existing rule"""
        db = get_db()
        
        from bson import ObjectId
        
        updates["updated_at"] = datetime.now()
        
        result = db.regulatory_alert_rules.update_one(
            {"_id": ObjectId(rule_id)},
            {"$set": updates}
        )
        
        return {
            "rule_id": rule_id,
            "modified_count": result.modified_count,
            "status": "updated" if result.modified_count > 0 else "not_found"
        }
    
    @classmethod
    def delete_rule(cls, rule_id: str) -> Dict:
        """Delete an alert rule"""
        db = get_db()
        
        from bson import ObjectId
        
        result = db.regulatory_alert_rules.delete_one({"_id": ObjectId(rule_id)})
        
        return {
            "rule_id": rule_id,
            "deleted_count": result.deleted_count,
            "status": "deleted" if result.deleted_count > 0 else "not_found"
        }
    
    @classmethod
    def evaluate_rules_for_update(
        cls,
        update_type: str,
        severity: str,
        department: str
    ) -> List[Dict]:
        """
        Evaluate which rules should trigger for a given update
        
        Returns list of matching rules ready to process
        """
        db = get_db()
        
        severity_score = cls.SEVERITY_HIERARCHY.get(severity.lower(), 0)
        
        # Get department rules
        rules = list(db.regulatory_alert_rules.find({
            "department": department,
            "enabled": True
        }))
        
        matching_rules = []
        
        for rule in rules:
            # Check update type
            if rule["update_type"] != "all" and rule["update_type"] != update_type:
                continue
            
            # Check severity threshold
            rule_severity_score = cls.SEVERITY_HIERARCHY.get(
                rule["severity_threshold"].lower(), 0
            )
            if severity_score < rule_severity_score:
                continue
            
            matching_rules.append({
                "_id": str(rule.get("_id")),
                "name": rule["name"],
                "channels": rule["channels"],
                "recipients": rule["recipients"]
            })
        
        return matching_rules
    
    @classmethod
    def get_rule_statistics(cls) -> Dict:
        """Get statistics about alert rules"""
        db = get_db()
        
        total_rules = db.regulatory_alert_rules.count_documents({})
        enabled_rules = db.regulatory_alert_rules.count_documents({"enabled": True})
        
        # Rules by department
        dept_stats = list(db.regulatory_alert_rules.aggregate([
            {
                "$group": {
                    "_id": "$department",
                    "count": {"$sum": 1},
                    "enabled": {
                        "$sum": {"$cond": ["$enabled", 1, 0]}
                    }
                }
            }
        ]))
        
        # Rules by update type coverage
        type_stats = list(db.regulatory_alert_rules.aggregate([
            {
                "$match": {"enabled": True}
            },
            {
                "$group": {
                    "_id": "$update_type",
                    "count": {"$sum": 1}
                }
            }
        ]))
        
        # Channel preferences
        channel_stats = {}
        pipeline = [
            {"$match": {"enabled": True}},
            {"$unwind": "$channels"},
            {"$group": {"_id": "$channels", "count": {"$sum": 1}}}
        ]
        
        for item in db.regulatory_alert_rules.aggregate(pipeline):
            channel_stats[item["_id"]] = item["count"]
        
        return {
            "total_rules": total_rules,
            "enabled_rules": enabled_rules,
            "by_department": dept_stats,
            "by_update_type": type_stats,
            "channel_preferences": channel_stats
        }
    
    @classmethod
    def export_rules(cls, department: str = None) -> List[Dict]:
        """Export rules for backup or import"""
        db = get_db()
        
        query = {}
        if department:
            query["department"] = department
        
        rules = list(db.regulatory_alert_rules.find(query))
        
        for rule in rules:
            rule["_id"] = str(rule.get("_id"))
        
        return rules
    
    @classmethod
    def import_rules(cls, rules_data: List[Dict]) -> Dict:
        """Import rules from export"""
        db = get_db()
        
        inserted_count = 0
        errors = []
        
        for rule in rules_data:
            try:
                # Remove _id if present to allow MongoDB to generate new ones
                rule.pop("_id", None)
                
                db.regulatory_alert_rules.insert_one(rule)
                inserted_count += 1
            except Exception as e:
                errors.append({
                    "rule": rule.get("name"),
                    "error": str(e)
                })
        
        return {
            "inserted_count": inserted_count,
            "error_count": len(errors),
            "errors": errors
        }
    
    @classmethod
    def get_default_rules(cls) -> List[Dict]:
        """Get recommended default rules for common departments"""
        return [
            {
                "name": "Critical Compliance Alert - Compliance Team",
                "department": "Compliance",
                "update_type": "compliance_regulation",
                "severity_threshold": "critical",
                "channels": ["email", "sms", "dashboard", "webhook"],
                "recipients": ["compliance@hospital.com"],
                "description": "Alert compliance team immediately for critical regulatory changes"
            },
            {
                "name": "Medical Safety - Clinical Leadership",
                "department": "Clinical",
                "update_type": "medical_safety_update",
                "severity_threshold": "serious",
                "channels": ["email", "sms", "dashboard"],
                "recipients": ["chief_medical_officer@hospital.com", "nursing@hospital.com"],
                "description": "Alert clinical teams about serious medical safety updates"
            },
            {
                "name": "Billing Prior Auth Changes - Revenue Cycle",
                "department": "Billing",
                "update_type": "reimbursement_policy",
                "severity_threshold": "warning",
                "channels": ["email", "dashboard"],
                "recipients": ["billing_director@hospital.com"],
                "description": "Alert billing team about prior auth and coverage changes"
            },
            {
                "name": "FDA Drug Recalls - Pharmacy",
                "department": "Pharmacy",
                "update_type": "medical_safety_update",
                "severity_threshold": "critical",
                "channels": ["sms", "email", "dashboard"],
                "recipients": ["pharmacy_director@hospital.com"],
                "description": "Immediate alert to pharmacy about drug recalls"
            },
            {
                "name": "Audit Program - Coding",
                "department": "Coding",
                "update_type": "compliance_regulation",
                "severity_threshold": "high",
                "channels": ["email", "dashboard"],
                "recipients": ["coding_manager@hospital.com"],
                "description": "Alert coding team about payer audit programs"
            }
        ]
