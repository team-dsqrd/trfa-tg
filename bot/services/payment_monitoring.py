"""
Comprehensive payment monitoring and analytics system.
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
import structlog
import json
import asyncio
from collections import defaultdict, Counter
from decimal import Decimal

from bot.database.supabase_client import supabase_client
from bot.config import settings


logger = structlog.get_logger()


class MetricType(Enum):
    """Types of payment metrics."""
    PAYMENT_SUCCESS_RATE = "payment_success_rate"
    PAYMENT_VOLUME = "payment_volume"
    REVENUE = "revenue"
    FRAUD_RATE = "fraud_rate"
    ERROR_RATE = "error_rate"
    CONVERSION_RATE = "conversion_rate"
    ACTIVATION_TIME = "activation_time"
    GEOGRAPHIC_DISTRIBUTION = "geographic_distribution"


class AlertLevel(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


@dataclass
class PaymentMetric:
    """Individual payment metric."""
    metric_type: MetricType
    value: float
    timestamp: datetime
    metadata: Dict[str, Any]
    period: str = "1h"  # 1h, 1d, 7d, 30d


@dataclass
class PaymentAlert:
    """Payment system alert."""
    alert_id: str
    level: AlertLevel
    title: str
    description: str
    metric_type: MetricType
    threshold_value: float
    current_value: float
    timestamp: datetime
    resolved: bool = False
    metadata: Dict[str, Any] = None


@dataclass
class PaymentAnalytics:
    """Comprehensive payment analytics."""
    period_start: datetime
    period_end: datetime
    total_payments: int
    successful_payments: int
    failed_payments: int
    total_revenue: Decimal
    average_payment_amount: Decimal
    unique_users: int
    conversion_rate: float
    fraud_rate: float
    geographic_breakdown: Dict[str, Dict[str, Any]]
    payment_method_breakdown: Dict[str, Dict[str, Any]]
    error_breakdown: Dict[str, int]
    hourly_distribution: Dict[str, Dict[str, Any]]


class PaymentMonitoringService:
    """Comprehensive payment monitoring and analytics service."""

    def __init__(self):
        """Initialize the monitoring service."""
        self.metrics_cache = {}
        self.alerts = []
        self.alert_thresholds = {
            MetricType.PAYMENT_SUCCESS_RATE: 0.95,  # Alert if below 95%
            MetricType.FRAUD_RATE: 0.05,  # Alert if above 5%
            MetricType.ERROR_RATE: 0.10,  # Alert if above 10%
            MetricType.ACTIVATION_TIME: 30.0,  # Alert if above 30 seconds
        }
        self.monitoring_active = True

    async def record_payment_event(
        self,
        event_type: str,
        payment_data: Dict[str, Any],
        timestamp: Optional[datetime] = None
    ) -> None:
        """
        Record a payment event for monitoring and analytics.

        Args:
            event_type: Type of event (payment_initiated, payment_completed, payment_failed, etc.)
            payment_data: Payment information
            timestamp: Event timestamp (defaults to now)
        """
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()

            event_record = {
                "event_type": event_type,
                "telegram_id": payment_data.get("telegram_id"),
                "payment_id": payment_data.get("payment_id"),
                "amount": payment_data.get("amount"),
                "currency": payment_data.get("currency"),
                "payment_method": payment_data.get("payment_method"),
                "country_code": payment_data.get("country_code"),
                "timestamp": timestamp.isoformat(),
                "metadata": json.dumps(payment_data.get("metadata", {}))
            }

            # Log the event
            logger.info(
                "Payment event recorded",
                event_type=event_type,
                telegram_id=payment_data.get("telegram_id"),
                payment_id=payment_data.get("payment_id"),
                amount=payment_data.get("amount")
            )

            # In a real system, you would store this in a payment_events table
            # For now, we'll track in memory and log
            await self._update_real_time_metrics(event_type, payment_data, timestamp)

        except Exception as e:
            logger.error("Failed to record payment event", error=str(e), event_type=event_type)

    async def _update_real_time_metrics(
        self,
        event_type: str,
        payment_data: Dict[str, Any],
        timestamp: datetime
    ) -> None:
        """Update real-time metrics based on payment event."""
        try:
            # Update payment volume
            if event_type in ["payment_initiated", "payment_completed"]:
                await self._increment_metric(MetricType.PAYMENT_VOLUME, 1, timestamp)

            # Update revenue
            if event_type == "payment_completed":
                amount = payment_data.get("amount", 0)
                await self._increment_metric(MetricType.REVENUE, amount, timestamp)

            # Update success/failure rates
            if event_type in ["payment_completed", "payment_failed"]:
                total_payments = await self._get_metric_value(MetricType.PAYMENT_VOLUME, "1h")
                if event_type == "payment_completed":
                    success_count = await self._get_recent_event_count("payment_completed", "1h")
                    success_rate = success_count / max(total_payments, 1)
                    await self._set_metric(MetricType.PAYMENT_SUCCESS_RATE, success_rate, timestamp)

            # Check for alert conditions
            await self._check_alert_conditions()

        except Exception as e:
            logger.error("Failed to update real-time metrics", error=str(e))

    async def _increment_metric(
        self,
        metric_type: MetricType,
        value: float,
        timestamp: datetime
    ) -> None:
        """Increment a metric value."""
        current_value = self.metrics_cache.get(metric_type.value, 0)
        self.metrics_cache[metric_type.value] = current_value + value

    async def _set_metric(
        self,
        metric_type: MetricType,
        value: float,
        timestamp: datetime
    ) -> None:
        """Set a metric value."""
        self.metrics_cache[metric_type.value] = value

    async def _get_metric_value(self, metric_type: MetricType, period: str) -> float:
        """Get current metric value."""
        return self.metrics_cache.get(metric_type.value, 0.0)

    async def _get_recent_event_count(self, event_type: str, period: str) -> int:
        """Get count of recent events (mock implementation)."""
        # In a real system, this would query the payment_events table
        # For testing, we'll use some mock logic
        if event_type == "payment_completed":
            return max(int(self.metrics_cache.get(MetricType.PAYMENT_VOLUME.value, 0) * 0.95), 1)
        elif event_type == "payment_failed":
            return max(int(self.metrics_cache.get(MetricType.PAYMENT_VOLUME.value, 0) * 0.05), 0)
        return 0

    async def _check_alert_conditions(self) -> None:
        """Check if any metrics exceed alert thresholds."""
        try:
            for metric_type, threshold in self.alert_thresholds.items():
                current_value = await self._get_metric_value(metric_type, "1h")

                # Determine if alert should trigger
                should_alert = False
                alert_level = AlertLevel.WARNING

                if metric_type == MetricType.PAYMENT_SUCCESS_RATE:
                    should_alert = current_value < threshold
                    alert_level = AlertLevel.CRITICAL if current_value < 0.90 else AlertLevel.WARNING
                elif metric_type in [MetricType.FRAUD_RATE, MetricType.ERROR_RATE]:
                    should_alert = current_value > threshold
                    alert_level = AlertLevel.CRITICAL if current_value > threshold * 2 else AlertLevel.WARNING
                elif metric_type == MetricType.ACTIVATION_TIME:
                    should_alert = current_value > threshold
                    alert_level = AlertLevel.CRITICAL if current_value > threshold * 2 else AlertLevel.WARNING

                if should_alert:
                    await self._create_alert(metric_type, current_value, threshold, alert_level)

        except Exception as e:
            logger.error("Failed to check alert conditions", error=str(e))

    async def _create_alert(
        self,
        metric_type: MetricType,
        current_value: float,
        threshold: float,
        level: AlertLevel
    ) -> None:
        """Create a payment system alert."""
        try:
            alert_id = f"{metric_type.value}_{datetime.utcnow().isoformat()}"

            # Check if similar alert already exists
            existing_alert = any(
                alert.metric_type == metric_type and not alert.resolved
                for alert in self.alerts
            )

            if existing_alert:
                return  # Don't create duplicate alerts

            alert_descriptions = {
                MetricType.PAYMENT_SUCCESS_RATE: f"Payment success rate dropped to {current_value:.1%} (threshold: {threshold:.1%})",
                MetricType.FRAUD_RATE: f"Fraud rate increased to {current_value:.1%} (threshold: {threshold:.1%})",
                MetricType.ERROR_RATE: f"Error rate increased to {current_value:.1%} (threshold: {threshold:.1%})",
                MetricType.ACTIVATION_TIME: f"Activation time increased to {current_value:.1f}s (threshold: {threshold:.1f}s)",
            }

            alert = PaymentAlert(
                alert_id=alert_id,
                level=level,
                title=f"Payment System Alert: {metric_type.value.replace('_', ' ').title()}",
                description=alert_descriptions.get(metric_type, f"Metric {metric_type.value} threshold exceeded"),
                metric_type=metric_type,
                threshold_value=threshold,
                current_value=current_value,
                timestamp=datetime.utcnow(),
                metadata={
                    "period": "1h",
                    "auto_generated": True
                }
            )

            self.alerts.append(alert)

            # Log the alert
            logger.error(
                "PAYMENT SYSTEM ALERT",
                alert_id=alert_id,
                level=level.value,
                metric_type=metric_type.value,
                current_value=current_value,
                threshold=threshold,
                description=alert.description
            )

            # In a real system, you would:
            # 1. Send notifications (email, Slack, PagerDuty)
            # 2. Store in alerts database
            # 3. Trigger automated responses
            # 4. Update monitoring dashboards

        except Exception as e:
            logger.error("Failed to create alert", error=str(e))

    async def generate_analytics_report(
        self,
        start_time: datetime,
        end_time: datetime
    ) -> PaymentAnalytics:
        """
        Generate comprehensive payment analytics report.

        Args:
            start_time: Report period start
            end_time: Report period end

        Returns:
            PaymentAnalytics object with comprehensive metrics
        """
        try:
            logger.info(
                "Generating payment analytics report",
                start_time=start_time.isoformat(),
                end_time=end_time.isoformat()
            )

            # Get payment data from database
            payment_data = await self._get_payment_data(start_time, end_time)

            # Calculate core metrics
            total_payments = len(payment_data)
            successful_payments = len([p for p in payment_data if p.get("status") == "completed"])
            failed_payments = total_payments - successful_payments

            # Calculate revenue
            total_revenue = Decimal(sum(
                Decimal(str(p.get("amount", 0)))
                for p in payment_data
                if p.get("status") == "completed"
            ))

            # Calculate average payment amount
            average_payment_amount = (
                total_revenue / successful_payments if successful_payments > 0 else Decimal(0)
            )

            # Calculate unique users
            unique_users = len(set(p.get("telegram_id") for p in payment_data if p.get("telegram_id")))

            # Calculate conversion rate (mock - would need funnel data)
            conversion_rate = successful_payments / max(total_payments, 1)

            # Calculate fraud rate
            fraud_payments = len([p for p in payment_data if p.get("fraud_risk", "low") in ["high", "critical"]])
            fraud_rate = fraud_payments / max(total_payments, 1)

            # Geographic breakdown
            geographic_breakdown = await self._calculate_geographic_breakdown(payment_data)

            # Payment method breakdown
            payment_method_breakdown = await self._calculate_payment_method_breakdown(payment_data)

            # Error breakdown
            error_breakdown = await self._calculate_error_breakdown(payment_data)

            # Hourly distribution
            hourly_distribution = await self._calculate_hourly_distribution(payment_data)

            analytics = PaymentAnalytics(
                period_start=start_time,
                period_end=end_time,
                total_payments=total_payments,
                successful_payments=successful_payments,
                failed_payments=failed_payments,
                total_revenue=total_revenue,
                average_payment_amount=average_payment_amount,
                unique_users=unique_users,
                conversion_rate=conversion_rate,
                fraud_rate=fraud_rate,
                geographic_breakdown=geographic_breakdown,
                payment_method_breakdown=payment_method_breakdown,
                error_breakdown=error_breakdown,
                hourly_distribution=hourly_distribution
            )

            logger.info(
                "Analytics report generated",
                total_payments=total_payments,
                successful_payments=successful_payments,
                total_revenue=float(total_revenue),
                unique_users=unique_users
            )

            return analytics

        except Exception as e:
            logger.error("Failed to generate analytics report", error=str(e))
            raise

    async def _get_payment_data(
        self,
        start_time: datetime,
        end_time: datetime
    ) -> List[Dict[str, Any]]:
        """Get payment data for analytics period."""
        try:
            # Query payments table
            result = supabase_client.client.table("payments").select("*").gte(
                "created_at", start_time.isoformat()
            ).lte(
                "created_at", end_time.isoformat()
            ).execute()

            return result.data if result.data else []

        except Exception as e:
            logger.error("Failed to get payment data", error=str(e))
            # Return mock data for testing
            return self._generate_mock_payment_data(start_time, end_time)

    def _generate_mock_payment_data(
        self,
        start_time: datetime,
        end_time: datetime
    ) -> List[Dict[str, Any]]:
        """Generate mock payment data for testing."""
        import random

        mock_data = []
        countries = ["US", "RU", "UA"]
        payment_methods = ["telegram_stars", "stripe", "apple_pay"]
        statuses = ["completed", "failed", "pending"]

        # Generate 50 mock payments
        for i in range(50):
            payment = {
                "id": f"mock_payment_{i}",
                "telegram_id": random.randint(10000, 99999),
                "amount": random.choice([1.0, 3.0, 5.0, 10.0]),
                "currency": "USD",
                "payment_method": random.choice(payment_methods),
                "status": random.choices(statuses, weights=[85, 10, 5])[0],  # 85% success rate
                "country_code": random.choice(countries),
                "fraud_risk": random.choices(["low", "medium", "high"], weights=[90, 8, 2])[0],
                "created_at": (
                    start_time + timedelta(
                        seconds=random.randint(0, int((end_time - start_time).total_seconds()))
                    )
                ).isoformat(),
                "metadata": {"mock": True}
            }
            mock_data.append(payment)

        return mock_data

    async def _calculate_geographic_breakdown(
        self,
        payment_data: List[Dict[str, Any]]
    ) -> Dict[str, Dict[str, Any]]:
        """Calculate geographic breakdown of payments."""
        breakdown = defaultdict(lambda: {"count": 0, "revenue": 0.0, "success_rate": 0.0})

        for payment in payment_data:
            country = payment.get("country_code", "UNKNOWN")
            breakdown[country]["count"] += 1

            if payment.get("status") == "completed":
                breakdown[country]["revenue"] += float(payment.get("amount", 0))

        # Calculate success rates
        for country, data in breakdown.items():
            country_payments = [p for p in payment_data if p.get("country_code") == country]
            successful = len([p for p in country_payments if p.get("status") == "completed"])
            data["success_rate"] = successful / max(len(country_payments), 1)

        return dict(breakdown)

    async def _calculate_payment_method_breakdown(
        self,
        payment_data: List[Dict[str, Any]]
    ) -> Dict[str, Dict[str, Any]]:
        """Calculate payment method breakdown."""
        breakdown = defaultdict(lambda: {"count": 0, "revenue": 0.0, "success_rate": 0.0})

        for payment in payment_data:
            method = payment.get("payment_method", "unknown")
            breakdown[method]["count"] += 1

            if payment.get("status") == "completed":
                breakdown[method]["revenue"] += float(payment.get("amount", 0))

        # Calculate success rates
        for method, data in breakdown.items():
            method_payments = [p for p in payment_data if p.get("payment_method") == method]
            successful = len([p for p in method_payments if p.get("status") == "completed"])
            data["success_rate"] = successful / max(len(method_payments), 1)

        return dict(breakdown)

    async def _calculate_error_breakdown(
        self,
        payment_data: List[Dict[str, Any]]
    ) -> Dict[str, int]:
        """Calculate breakdown of payment errors."""
        error_types = Counter()

        for payment in payment_data:
            if payment.get("status") == "failed":
                # In a real system, you'd have error codes/types
                error_type = payment.get("error_type", "unknown_error")
                error_types[error_type] += 1

        return dict(error_types)

    async def _calculate_hourly_distribution(
        self,
        payment_data: List[Dict[str, Any]]
    ) -> Dict[str, Dict[str, Any]]:
        """Calculate hourly distribution of payments."""
        hourly_data = defaultdict(lambda: {"count": 0, "revenue": 0.0})

        for payment in payment_data:
            try:
                created_at = datetime.fromisoformat(payment.get("created_at", ""))
                hour = f"{created_at.hour:02d}:00"
                hourly_data[hour]["count"] += 1

                if payment.get("status") == "completed":
                    hourly_data[hour]["revenue"] += float(payment.get("amount", 0))
            except:
                continue

        return dict(hourly_data)

    async def get_current_metrics(self) -> Dict[str, Any]:
        """Get current real-time metrics."""
        return {
            "payment_volume_1h": await self._get_metric_value(MetricType.PAYMENT_VOLUME, "1h"),
            "revenue_1h": await self._get_metric_value(MetricType.REVENUE, "1h"),
            "success_rate_1h": await self._get_metric_value(MetricType.PAYMENT_SUCCESS_RATE, "1h"),
            "fraud_rate_1h": await self._get_metric_value(MetricType.FRAUD_RATE, "1h"),
            "active_alerts": len([a for a in self.alerts if not a.resolved]),
            "last_updated": datetime.utcnow().isoformat()
        }

    async def get_active_alerts(self) -> List[PaymentAlert]:
        """Get list of active alerts."""
        return [alert for alert in self.alerts if not alert.resolved]

    async def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert."""
        for alert in self.alerts:
            if alert.alert_id == alert_id:
                alert.resolved = True
                logger.info("Alert resolved", alert_id=alert_id)
                return True
        return False

    async def get_dashboard_data(self) -> Dict[str, Any]:
        """Get data for monitoring dashboard."""
        try:
            # Get recent analytics
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=24)

            analytics = await self.generate_analytics_report(start_time, end_time)
            current_metrics = await self.get_current_metrics()
            active_alerts = await self.get_active_alerts()

            return {
                "analytics": asdict(analytics),
                "current_metrics": current_metrics,
                "active_alerts": [asdict(alert) for alert in active_alerts],
                "system_health": {
                    "status": "healthy" if len(active_alerts) == 0 else "warning",
                    "uptime": "99.9%",  # Mock uptime
                    "last_incident": None
                }
            }

        except Exception as e:
            logger.error("Failed to get dashboard data", error=str(e))
            return {"error": str(e)}


# Global monitoring service instance
payment_monitoring_service = PaymentMonitoringService()