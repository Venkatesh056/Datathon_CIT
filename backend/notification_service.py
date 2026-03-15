"""
Notification Service - Email/SMS Alerts for Critical Updates
Sends automated notifications when CRITICAL or HIGH-priority regulatory updates are detected.
"""

from typing import Dict, List, Optional
from datetime import datetime
from enum import Enum
from db import get_db


class NotificationChannel(str, Enum):
    """Notification delivery channels"""
    EMAIL = "email"
    SMS = "sms"
    DASHBOARD = "dashboard"
    WEBHOOK = "webhook"


class NotificationPriority(str, Enum):
    """Notification priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class NotificationService:
    """Manages regulatory alerts and notifications"""
    
    # Mock email/SMS providers (to be replaced with real Twilio, SendGrid, etc.)
    EMAIL_PROVIDER = "sendgrid"  # or "aws_ses", "smtp"
    SMS_PROVIDER = "twilio"       # or "aws_sns"
    
    @classmethod
    def send_notification(
        cls,
        title: str,
        message: str,
        update_id: str,
        update_type: str,
        severity: str,
        channels: List[str] = None,
        recipients: List[str] = None,
        priority: str = "high"
    ) -> Dict:
        """
        Send notification about a regulatory update
        
        Args:
            title: Alert title
            message: Alert message
            update_id: Related update ID
            update_type: reimbursement_policy, compliance_regulation, medical_safety_update, clinical_guideline_update
            severity: critical, serious, high, medium, low
            channels: List of channels (email, sms, dashboard, webhook)
            recipients: Email/phone recipients
            priority: Notification priority
        
        Returns:
            {
                "notification_id": str,
                "status": "sent" | "pending" | "failed",
                "channels": Dict,
                "timestamp": str
            }
        """
        db = get_db()
        
        if not channels:
            channels = cls._get_default_channels(severity)
        if not recipients:
            recipients = cls._get_default_recipients(update_type)
        
        notification_id = cls._generate_notification_id()
        now = datetime.now()
        
        channel_results = {}
        
        # Send via each channel
        for channel in channels:
            try:
                if channel == NotificationChannel.EMAIL.value:
                    result = cls._send_email(title, message, recipients, severity)
                    channel_results["email"] = result
                
                elif channel == NotificationChannel.SMS.value:
                    result = cls._send_sms(title, message, recipients, severity)
                    channel_results["sms"] = result
                
                elif channel == NotificationChannel.DASHBOARD.value:
                    result = cls._store_dashboard_alert(notification_id, title, message, severity)
                    channel_results["dashboard"] = result
                
                elif channel == NotificationChannel.WEBHOOK.value:
                    result = cls._trigger_webhooks(
                        notification_id, title, message, update_type, severity
                    )
                    channel_results["webhook"] = result
            
            except Exception as e:
                channel_results[channel] = {
                    "status": "failed",
                    "error": str(e)
                }
        
        # Store notification record
        notification_record = {
            "_id": notification_id,
            "title": title,
            "message": message,
            "update_id": update_id,
            "update_type": update_type,
            "severity": severity,
            "priority": priority,
            "channels": channels,
            "recipients": recipients,
            "channel_results": channel_results,
            "created_at": now,
            "sent_at": now,
            "status": cls._determine_status(channel_results)
        }
        
        db.regulatory_notifications.insert_one(notification_record)
        
        return {
            "notification_id": notification_id,
            "status": notification_record["status"],
            "channels_attempted": channels,
            "channel_results": channel_results,
            "timestamp": now.isoformat()
        }
    
    @staticmethod
    def _send_email(title: str, message: str, recipients: List[str], severity: str) -> Dict:
        """
        Send email notification
        In production, integrate with SendGrid, AWS SES, or SMTP
        """
        # Mock implementation - in production, use real email service
        print(f"[EMAIL] Sending to {recipients}: {title}")
        
        # Example real integration:
        # import sendgrid
        # sg = sendgrid.SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
        # message = Mail(...)
        # sg.send(message)
        
        return {
            "status": "sent",
            "channel": "email",
            "recipients": recipients,
            "message_id": f"email_{datetime.now().timestamp()}"
        }
    
    @staticmethod
    def _send_sms(title: str, message: str, recipients: List[str], severity: str) -> Dict:
        """
        Send SMS notification
        In production, integrate with Twilio or AWS SNS
        """
        # Mock implementation - in production, use real SMS service
        print(f"[SMS] Sending to {recipients}: {title}")
        
        # Example real integration:
        # from twilio.rest import Client
        # client = Client(account_sid, auth_token)
        # client.messages.create(body=message, from_="+1...", to=phone)
        
        return {
            "status": "sent",
            "channel": "sms",
            "recipients": recipients,
            "message_id": f"sms_{datetime.now().timestamp()}"
        }
    
    @staticmethod
    def _store_dashboard_alert(notification_id: str, title: str, message: str, severity: str) -> Dict:
        """Store alert for dashboard display"""
        db = get_db()
        
        db.regulatory_alerts.insert_one({
            "notification_id": notification_id,
            "title": title,
            "message": message,
            "severity": severity,
            "created_at": datetime.now(),
            "read": False
        })
        
        return {
            "status": "stored",
            "channel": "dashboard",
            "alert_id": notification_id
        }
    
    @staticmethod
    def _trigger_webhooks(notification_id: str, title: str, message: str, update_type: str, severity: str) -> Dict:
        """
        Trigger registered webhooks for external system integration
        In production, send HTTP POST to registered webhook URLs
        """
        db = get_db()
        
        # Get registered webhooks
        webhooks = db.regulatory_webhooks.find({"active": True})
        
        webhook_results = []
        for webhook in webhooks:
            try:
                # In production: use requests.post() to trigger webhook
                # requests.post(webhook['url'], json={...}, timeout=5)
                
                webhook_results.append({
                    "webhook_id": str(webhook.get("_id")),
                    "url": webhook.get("url"),
                    "status": "triggered"
                })
            except Exception as e:
                webhook_results.append({
                    "webhook_url": webhook.get("url"),
                    "status": "failed",
                    "error": str(e)
                })
        
        return {
            "status": "webhooks_triggered",
            "channel": "webhook",
            "webhooks_count": len(webhook_results),
            "results": webhook_results
        }
    
    @staticmethod
    def _get_default_channels(severity: str) -> List[str]:
        """Determine default notification channels based on severity"""
        if severity in ["critical", "serious"]:
            return [
                NotificationChannel.EMAIL.value,
                NotificationChannel.SMS.value,
                NotificationChannel.DASHBOARD.value,
                NotificationChannel.WEBHOOK.value
            ]
        elif severity == "warning":
            return [
                NotificationChannel.EMAIL.value,
                NotificationChannel.DASHBOARD.value
            ]
        else:
            return [NotificationChannel.DASHBOARD.value]
    
    @staticmethod
    def _get_default_recipients(update_type: str) -> List[str]:
        """Get default recipients based on update type"""
        db = get_db()
        
        # Get configured contact lists
        config = db.notification_config.find_one({"type": update_type})
        
        if config:
            return config.get("recipients", [])
        
        # Fallback to general compliance team
        default_config = db.notification_config.find_one({"type": "default"})
        return default_config.get("recipients", []) if default_config else []
    
    @staticmethod
    def _generate_notification_id() -> str:
        """Generate unique notification ID"""
        import hashlib
        import random
        seed = f"{datetime.now().isoformat()}{random.random()}"
        return "notif_" + hashlib.md5(seed.encode()).hexdigest()[:12]
    
    @staticmethod
    def _determine_status(channel_results: Dict) -> str:
        """Determine overall notification status"""
        if all(r.get("status") == "sent" or r.get("status") == "stored" or r.get("status") == "triggered" 
               for r in channel_results.values()):
            return "sent"
        elif any(r.get("status") in ["sent", "stored", "triggered"] for r in channel_results.values()):
            return "partial"
        else:
            return "failed"
    
    @classmethod
    def create_alert_rule(
        cls,
        name: str,
        update_type: str,
        severity_threshold: str,
        channels: List[str],
        recipients: List[str],
        department: str = None,
        enabled: bool = True
    ) -> Dict:
        """
        Create an alert rule for automatic notifications
        
        Args:
            name: Rule name
            update_type: Type of update to trigger on
            severity_threshold: Minimum severity (critical, serious, warning, informational)
            channels: Notification channels
            recipients: Recipients (emails/phones)
            department: Optional - only alert for specific department
        """
        db = get_db()
        
        rule = {
            "name": name,
            "update_type": update_type,
            "severity_threshold": severity_threshold,
            "channels": channels,
            "recipients": recipients,
            "department": department,
            "enabled": enabled,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }
        
        result = db.regulatory_alert_rules.insert_one(rule)
        
        return {
            "rule_id": str(result.inserted_id),
            "name": name,
            "status": "created"
        }
    
    @classmethod
    def get_alert_rules(cls) -> List[Dict]:
        """Get all alert rules"""
        db = get_db()
        rules = list(db.regulatory_alert_rules.find({"enabled": True}))
        for rule in rules:
            rule["_id"] = str(rule["_id"])
        return rules
    
    @classmethod
    def evaluate_alert_rules(cls, update_type: str, severity: str, department: str = None) -> List[Dict]:
        """
        Evaluate which alert rules should be triggered for an update
        
        Returns:
            List of matching rules
        """
        db = get_db()
        
        # Severity hierarchy for comparison
        severity_order = {"critical": 4, "serious": 3, "warning": 2, "informational": 1}
        update_severity_score = severity_order.get(severity.lower(), 0)
        
        matching_rules = []
        
        rules = list(db.regulatory_alert_rules.find({"enabled": True}))
        
        for rule in rules:
            # Check update type match
            if rule["update_type"] != "all" and rule["update_type"] != update_type:
                continue
            
            # Check severity threshold
            rule_severity_score = severity_order.get(rule["severity_threshold"].lower(), 0)
            if update_severity_score < rule_severity_score:
                continue
            
            # Check department if specified
            if rule.get("department") and rule["department"] != department:
                continue
            
            matching_rules.append(rule)
        
        return matching_rules
    
    @classmethod
    def get_notification_history(cls, limit: int = 50) -> List[Dict]:
        """Get recent notification history"""
        db = get_db()
        
        notifications = list(
            db.regulatory_notifications.find()
            .sort("created_at", -1)
            .limit(limit)
        )
        
        for notif in notifications:
            notif["_id"] = str(notif["_id"])
        
        return notifications
    
    @classmethod
    def register_webhook(cls, url: str, description: str = "", events: List[str] = None) -> Dict:
        """
        Register a webhook for receiving regulatory update notifications
        
        Args:
            url: Webhook URL
            description: Optional description
            events: Event types to subscribe to
        """
        db = get_db()
        
        if not events:
            events = ["critical_update", "compliance_alert", "safety_alert"]
        
        webhook = {
            "url": url,
            "description": description,
            "events": events,
            "active": True,
            "created_at": datetime.now(),
            "last_triggered": None,
            "success_count": 0,
            "failure_count": 0
        }
        
        result = db.regulatory_webhooks.insert_one(webhook)
        
        return {
            "webhook_id": str(result.inserted_id),
            "url": url,
            "status": "registered"
        }
    
    @classmethod
    def get_registered_webhooks(cls) -> List[Dict]:
        """Get all registered webhooks"""
        db = get_db()
        webhooks = list(db.regulatory_webhooks.find({"active": True}))
        for webhook in webhooks:
            webhook["_id"] = str(webhook["_id"])
        return webhooks
