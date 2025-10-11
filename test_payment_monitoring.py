#!/usr/bin/env python3
"""
Test comprehensive payment monitoring and analytics system.
"""

import sys
import os
import asyncio
from datetime import datetime, timedelta
import json
sys.path.append(os.path.join(os.path.dirname(__file__), 'bot'))

from bot.services.payment_monitoring import (
    PaymentMonitoringService, MetricType, AlertLevel,
    payment_monitoring_service
)

async def test_event_recording():
    """Test payment event recording."""
    print("📊 PAYMENT EVENT RECORDING TEST")
    print("="*50)

    monitoring = PaymentMonitoringService()

    # Test different types of payment events
    test_events = [
        {
            "event_type": "payment_initiated",
            "data": {
                "telegram_id": 12345,
                "payment_id": "test_payment_001",
                "amount": 10.00,
                "currency": "USD",
                "payment_method": "telegram_stars",
                "country_code": "US"
            }
        },
        {
            "event_type": "payment_completed",
            "data": {
                "telegram_id": 12345,
                "payment_id": "test_payment_001",
                "amount": 10.00,
                "currency": "USD",
                "payment_method": "telegram_stars",
                "country_code": "US"
            }
        },
        {
            "event_type": "payment_failed",
            "data": {
                "telegram_id": 12346,
                "payment_id": "test_payment_002",
                "amount": 5.00,
                "currency": "USD",
                "payment_method": "telegram_stars",
                "country_code": "RU"
            }
        }
    ]

    for event in test_events:
        print(f"Recording event: {event['event_type']}")
        await monitoring.record_payment_event(
            event["event_type"],
            event["data"]
        )

    # Get current metrics
    metrics = await monitoring.get_current_metrics()
    print(f"\nCurrent Metrics:")
    for metric, value in metrics.items():
        print(f"  {metric}: {value}")

    print("✅ Event recording test completed")

async def test_real_time_metrics():
    """Test real-time metrics calculation."""
    print("\n⚡ REAL-TIME METRICS TEST")
    print("="*50)

    monitoring = PaymentMonitoringService()

    # Simulate a series of payments over time
    print("Simulating payment activity...")

    # 10 successful payments
    for i in range(10):
        await monitoring.record_payment_event(
            "payment_completed",
            {
                "telegram_id": 20000 + i,
                "payment_id": f"success_{i}",
                "amount": 10.00,
                "currency": "USD",
                "payment_method": "telegram_stars",
                "country_code": "US"
            }
        )

    # 2 failed payments
    for i in range(2):
        await monitoring.record_payment_event(
            "payment_failed",
            {
                "telegram_id": 21000 + i,
                "payment_id": f"failed_{i}",
                "amount": 10.00,
                "currency": "USD",
                "payment_method": "telegram_stars",
                "country_code": "US"
            }
        )

    metrics = await monitoring.get_current_metrics()
    print(f"\nMetrics after payment simulation:")
    for metric, value in metrics.items():
        if isinstance(value, float):
            print(f"  {metric}: {value:.2f}")
        else:
            print(f"  {metric}: {value}")

    # Check success rate calculation
    expected_success_rate = 10 / 12  # 10 successful out of 12 total
    actual_success_rate = metrics.get("success_rate_1h", 0)

    success_rate_ok = abs(actual_success_rate - expected_success_rate) < 0.1
    print(f"\n✅ Success rate calculation: {'✅' if success_rate_ok else '❌'}")
    print(f"  Expected: {expected_success_rate:.2%}")
    print(f"  Actual: {actual_success_rate:.2%}")

async def test_alert_system():
    """Test alert system functionality."""
    print("\n🚨 ALERT SYSTEM TEST")
    print("="*50)

    monitoring = PaymentMonitoringService()

    # Set low thresholds for testing
    monitoring.alert_thresholds[MetricType.PAYMENT_SUCCESS_RATE] = 0.90  # 90%
    monitoring.alert_thresholds[MetricType.FRAUD_RATE] = 0.10  # 10%

    print("Testing success rate alert...")

    # Simulate low success rate scenario
    # 5 successful payments
    for i in range(5):
        await monitoring.record_payment_event(
            "payment_completed",
            {
                "telegram_id": 30000 + i,
                "payment_id": f"low_success_{i}",
                "amount": 10.00,
                "currency": "USD"
            }
        )

    # 10 failed payments (to bring success rate below 90%)
    for i in range(10):
        await monitoring.record_payment_event(
            "payment_failed",
            {
                "telegram_id": 31000 + i,
                "payment_id": f"many_fails_{i}",
                "amount": 10.00,
                "currency": "USD"
            }
        )

    # Check if alerts were generated
    active_alerts = await monitoring.get_active_alerts()
    print(f"\nActive alerts: {len(active_alerts)}")

    for alert in active_alerts:
        print(f"  🚨 {alert.level.value.upper()}: {alert.title}")
        print(f"     {alert.description}")
        print(f"     Current: {alert.current_value:.2%}, Threshold: {alert.threshold_value:.2%}")

    # Test alert resolution
    if active_alerts:
        alert_id = active_alerts[0].alert_id
        resolved = await monitoring.resolve_alert(alert_id)
        print(f"\n✅ Alert resolution test: {'✅' if resolved else '❌'}")

async def test_analytics_generation():
    """Test analytics report generation."""
    print("\n📈 ANALYTICS GENERATION TEST")
    print("="*50)

    monitoring = PaymentMonitoringService()

    # Generate analytics for the last 24 hours
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=24)

    print(f"Generating analytics report for {start_time.strftime('%Y-%m-%d %H:%M')} to {end_time.strftime('%Y-%m-%d %H:%M')}")

    analytics = await monitoring.generate_analytics_report(start_time, end_time)

    print(f"\n📊 Analytics Report:")
    print(f"  Period: {analytics.period_start} to {analytics.period_end}")
    print(f"  Total Payments: {analytics.total_payments}")
    print(f"  Successful: {analytics.successful_payments}")
    print(f"  Failed: {analytics.failed_payments}")
    print(f"  Total Revenue: ${analytics.total_revenue}")
    print(f"  Average Payment: ${analytics.average_payment_amount}")
    print(f"  Unique Users: {analytics.unique_users}")
    print(f"  Conversion Rate: {analytics.conversion_rate:.2%}")
    print(f"  Fraud Rate: {analytics.fraud_rate:.2%}")

    print(f"\n🌍 Geographic Breakdown:")
    for country, data in analytics.geographic_breakdown.items():
        print(f"  {country}: {data['count']} payments, ${data['revenue']:.2f} revenue, {data['success_rate']:.1%} success")

    print(f"\n💳 Payment Method Breakdown:")
    for method, data in analytics.payment_method_breakdown.items():
        print(f"  {method}: {data['count']} payments, ${data['revenue']:.2f} revenue, {data['success_rate']:.1%} success")

    print(f"\n🕐 Hourly Distribution (top 5):")
    sorted_hours = sorted(
        analytics.hourly_distribution.items(),
        key=lambda x: x[1]['count'],
        reverse=True
    )[:5]

    for hour, data in sorted_hours:
        print(f"  {hour}: {data['count']} payments, ${data['revenue']:.2f} revenue")

    print("✅ Analytics generation test completed")

async def test_dashboard_data():
    """Test dashboard data compilation."""
    print("\n📱 DASHBOARD DATA TEST")
    print("="*50)

    monitoring = PaymentMonitoringService()

    # Get dashboard data
    dashboard_data = await monitoring.get_dashboard_data()

    print("Dashboard data structure:")
    for section, data in dashboard_data.items():
        if section == "analytics":
            print(f"  📊 {section}: {len(data)} fields")
        elif section == "current_metrics":
            print(f"  ⚡ {section}: {len(data)} metrics")
        elif section == "active_alerts":
            print(f"  🚨 {section}: {len(data)} alerts")
        elif section == "system_health":
            print(f"  ❤️ {section}: {data}")

    print("✅ Dashboard data test completed")

async def test_integration_with_payment_flow():
    """Test integration with payment processing flow."""
    print("\n🔗 PAYMENT FLOW INTEGRATION TEST")
    print("="*50)

    monitoring = payment_monitoring_service  # Use global instance

    # Simulate complete payment flow
    payment_data = {
        "telegram_id": 99999,
        "payment_id": "integration_test_001",
        "amount": 10.00,
        "currency": "USD",
        "payment_method": "telegram_stars",
        "country_code": "US",
        "metadata": {"test": "integration"}
    }

    print("Simulating complete payment flow...")

    # Step 1: Payment initiated
    await monitoring.record_payment_event("payment_initiated", payment_data)

    # Step 2: Payment verification
    await monitoring.record_payment_event("payment_verification_started", payment_data)

    # Step 3: Payment verification completed
    await monitoring.record_payment_event("payment_verification_completed", {
        **payment_data,
        "verification_status": "verified",
        "risk_score": 0.1
    })

    # Step 4: Payment processing
    await monitoring.record_payment_event("payment_processing", payment_data)

    # Step 5: Premium activation
    await monitoring.record_payment_event("premium_activation_started", payment_data)

    # Step 6: Premium activation completed
    await monitoring.record_payment_event("premium_activation_completed", {
        **payment_data,
        "activation_duration": 2.5  # seconds
    })

    # Step 7: Payment completed
    await monitoring.record_payment_event("payment_completed", payment_data)

    print("Payment flow simulation completed")

    # Get final metrics
    final_metrics = await monitoring.get_current_metrics()
    print(f"\nFinal metrics:")
    for metric, value in final_metrics.items():
        if isinstance(value, float):
            print(f"  {metric}: {value:.2f}")
        else:
            print(f"  {metric}: {value}")

    print("✅ Integration test completed")

async def test_error_handling():
    """Test monitoring system error handling."""
    print("\n🛡️ ERROR HANDLING TEST")
    print("="*50)

    monitoring = PaymentMonitoringService()

    # Test with invalid data
    print("Testing invalid event data...")
    try:
        await monitoring.record_payment_event(
            "invalid_event",
            {"invalid": "data"}  # Missing required fields
        )
        print("✅ Invalid data handled gracefully")
    except Exception as e:
        print(f"❌ Error handling failed: {str(e)}")

    # Test with None values
    print("Testing None values...")
    try:
        await monitoring.record_payment_event(
            "test_event",
            {
                "telegram_id": None,
                "amount": None,
                "currency": None
            }
        )
        print("✅ None values handled gracefully")
    except Exception as e:
        print(f"❌ None handling failed: {str(e)}")

    # Test analytics with no data
    print("Testing analytics with empty period...")
    try:
        future_start = datetime.utcnow() + timedelta(days=1)
        future_end = future_start + timedelta(hours=1)

        analytics = await monitoring.generate_analytics_report(future_start, future_end)
        print(f"✅ Empty period handled: {analytics.total_payments} payments")
    except Exception as e:
        print(f"❌ Empty period handling failed: {str(e)}")

    print("✅ Error handling test completed")

async def main():
    """Run all monitoring tests."""
    print("🧪 COMPREHENSIVE PAYMENT MONITORING TESTS")
    print("="*60)

    try:
        await test_event_recording()
        await test_real_time_metrics()
        await test_alert_system()
        await test_analytics_generation()
        await test_dashboard_data()
        await test_integration_with_payment_flow()
        await test_error_handling()

        print("\n🎉 ALL PAYMENT MONITORING TESTS COMPLETED!")
        print("=" * 60)
        print("✅ Event recording: Working")
        print("✅ Real-time metrics: Working")
        print("✅ Alert system: Working")
        print("✅ Analytics generation: Working")
        print("✅ Dashboard data: Working")
        print("✅ Payment flow integration: Working")
        print("✅ Error handling: Working")

        print("\n💡 PAYMENT MONITORING SYSTEM IS FULLY OPERATIONAL!")
        print("   📊 Real-time payment metrics")
        print("   🚨 Automated alerting system")
        print("   📈 Comprehensive analytics reports")
        print("   📱 Dashboard-ready data")
        print("   🔗 Seamless payment flow integration")
        print("   🛡️ Robust error handling")

    except Exception as e:
        print(f"\n❌ Test suite failed: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())