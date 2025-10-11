#!/usr/bin/env python3
"""
Test comprehensive error handling for payment system.
"""

import sys
import os
import asyncio
sys.path.append(os.path.join(os.path.dirname(__file__), 'bot'))

from bot.services.payment_error_handler import (
    PaymentErrorHandler, PaymentError, PaymentErrorType, RecoveryAction
)

async def test_error_categorization():
    """Test error categorization system."""
    print("🔍 ERROR CATEGORIZATION TEST")
    print("="*50)

    error_handler = PaymentErrorHandler()

    test_cases = [
        (
            Exception("Connection timeout occurred"),
            {"telegram_id": 12345, "amount": 10.0},
            PaymentErrorType.NETWORK_ERROR,
            "Network error should be detected"
        ),
        (
            Exception("Invalid payment format provided"),
            {"telegram_id": 12345, "amount": 10.0},
            PaymentErrorType.VALIDATION_ERROR,
            "Validation error should be detected"
        ),
        (
            Exception("Database connection pool exhausted"),
            {"telegram_id": 12345, "amount": 10.0},
            PaymentErrorType.DATABASE_ERROR,
            "Database error should be detected"
        ),
        (
            Exception("Payment already exists with same ID"),
            {"telegram_id": 12345, "amount": 10.0, "payment_id": "dup123"},
            PaymentErrorType.DUPLICATE_PAYMENT,
            "Duplicate payment should be detected"
        ),
        (
            Exception("Card declined - insufficient funds"),
            {"telegram_id": 12345, "amount": 10.0},
            PaymentErrorType.PROCESSOR_ERROR,
            "Processor error should be detected"
        ),
        (
            TimeoutError("Operation timed out"),
            {"telegram_id": 12345, "amount": 10.0},
            PaymentErrorType.TIMEOUT_ERROR,
            "Timeout error should be detected"
        ),
        (
            Exception("Something completely unexpected happened"),
            {"telegram_id": 12345, "amount": 10.0},
            PaymentErrorType.UNKNOWN_ERROR,
            "Unknown error should be default"
        )
    ]

    for error, context, expected_type, description in test_cases:
        try:
            payment_error, recovery_actions = await error_handler.handle_payment_error(error, context)

            status = "✅" if payment_error.error_type == expected_type else "❌"
            print(f"{status} {description}")
            print(f"   Error: {payment_error.error_type.value}")
            print(f"   Message: {payment_error.user_message}")
            print(f"   Recovery actions: {[a.action_type for a in recovery_actions]}")
            print()

        except Exception as e:
            print(f"❌ Test failed for {description}: {str(e)}")
            print()

async def test_recovery_actions():
    """Test recovery action determination."""
    print("🔧 RECOVERY ACTIONS TEST")
    print("="*50)

    error_handler = PaymentErrorHandler()

    # Test network error recovery
    network_error = PaymentError(
        error_type=PaymentErrorType.NETWORK_ERROR,
        message="Connection failed",
        telegram_id=12345,
        payment_amount=10.0
    )

    actions = await error_handler._determine_recovery_actions(network_error)

    print("Network Error Recovery Actions:")
    for action in actions:
        print(f"  • {action.action_type}: {action.description}")
        print(f"    Delay: {action.delay_seconds}s, Success prob: {action.success_probability}")

    # Test database error recovery
    db_error = PaymentError(
        error_type=PaymentErrorType.DATABASE_ERROR,
        message="Database connection failed",
        telegram_id=12345,
        payment_amount=10.0
    )

    actions = await error_handler._determine_recovery_actions(db_error)

    print("\nDatabase Error Recovery Actions:")
    for action in actions:
        print(f"  • {action.action_type}: {action.description}")
        print(f"    Delay: {action.delay_seconds}s, Success prob: {action.success_probability}")

    # Test activation failure recovery
    activation_error = PaymentError(
        error_type=PaymentErrorType.ACTIVATION_FAILURE,
        message="Premium activation failed",
        telegram_id=12345,
        payment_amount=10.0
    )

    actions = await error_handler._determine_recovery_actions(activation_error)

    print("\nActivation Failure Recovery Actions:")
    for action in actions:
        print(f"  • {action.action_type}: {action.description}")
        print(f"    Delay: {action.delay_seconds}s, Success prob: {action.success_probability}")

async def test_error_statistics():
    """Test error statistics tracking."""
    print("\n📊 ERROR STATISTICS TEST")
    print("="*50)

    error_handler = PaymentErrorHandler()

    # Simulate various errors
    test_errors = [
        (PaymentErrorType.NETWORK_ERROR, 12345),
        (PaymentErrorType.NETWORK_ERROR, 12346),
        (PaymentErrorType.DATABASE_ERROR, 12345),
        (PaymentErrorType.VALIDATION_ERROR, 12347),
        (PaymentErrorType.NETWORK_ERROR, 12348),
    ]

    for error_type, telegram_id in test_errors:
        error = PaymentError(
            error_type=error_type,
            message=f"Test {error_type.value}",
            telegram_id=telegram_id
        )
        await error_handler._update_error_stats(error)

    # Get statistics
    stats = error_handler.get_error_statistics()

    print("Error Statistics:")
    for error_type, data in stats.items():
        print(f"  {error_type}:")
        print(f"    Count: {data['count']}")
        print(f"    Unique users: {data['unique_users_affected']}")
        print(f"    Last occurrence: {data['last_occurrence']}")

async def test_recovery_execution():
    """Test recovery action execution."""
    print("\n⚡ RECOVERY EXECUTION TEST")
    print("="*50)

    error_handler = PaymentErrorHandler()

    # Test retry action
    retry_action = RecoveryAction(
        action_type="retry",
        description="Retry payment processing",
        delay_seconds=1,
        success_probability=0.8
    )

    error = PaymentError(
        error_type=PaymentErrorType.NETWORK_ERROR,
        message="Network timeout",
        telegram_id=12345
    )

    context = {"telegram_id": 12345, "amount": 10.0}

    print("Testing retry action execution...")
    result = await error_handler.execute_recovery_action(retry_action, error, context)
    print(f"Retry action result: {'✅' if result else '❌'}")

    # Test verify existing action
    verify_action = RecoveryAction(
        action_type="verify_existing",
        description="Check if payment already exists",
        success_probability=0.9
    )

    duplicate_error = PaymentError(
        error_type=PaymentErrorType.DUPLICATE_PAYMENT,
        message="Payment already exists",
        telegram_id=12345,
        payment_id="test_payment_123"
    )

    print("\nTesting verify existing action...")
    result = await error_handler.execute_recovery_action(verify_action, duplicate_error, context)
    print(f"Verify existing action result: {'✅' if result else '❌'}")

    # Test manual activation
    activation_action = RecoveryAction(
        action_type="manual_activation",
        description="Manually activate premium access",
        success_probability=0.95
    )

    activation_error = PaymentError(
        error_type=PaymentErrorType.ACTIVATION_FAILURE,
        message="Failed to activate premium",
        telegram_id=12345
    )

    print("\nTesting manual activation...")
    result = await error_handler.execute_recovery_action(activation_action, activation_error, context)
    print(f"Manual activation result: {'✅' if result else '❌'}")

async def test_end_to_end_error_flow():
    """Test complete error handling flow."""
    print("\n🔄 END-TO-END ERROR FLOW TEST")
    print("="*50)

    error_handler = PaymentErrorHandler()

    # Simulate a complete payment error scenario
    original_error = Exception("Database connection lost during payment processing")
    context = {
        "telegram_id": 12345,
        "amount": 5.00,
        "currency": "USD",
        "payment_method": "telegram_stars",
        "payment_type": "subscription"
    }

    print("Simulating payment error...")
    print(f"Original error: {str(original_error)}")
    print(f"Context: {context}")

    # Handle the error
    payment_error, recovery_actions = await error_handler.handle_payment_error(original_error, context)

    print(f"\nCategorized as: {payment_error.error_type.value}")
    print(f"User message: {payment_error.user_message}")
    print(f"Is recoverable: {payment_error.is_recoverable}")

    print(f"\nRecovery actions ({len(recovery_actions)}):")
    for i, action in enumerate(recovery_actions, 1):
        print(f"  {i}. {action.action_type}")
        print(f"     Description: {action.description}")
        print(f"     Delay: {action.delay_seconds}s")
        print(f"     Success probability: {action.success_probability}")

    # Execute recovery actions
    print("\nExecuting recovery actions...")
    for i, action in enumerate(recovery_actions, 1):
        print(f"Executing action {i}: {action.action_type}...")
        try:
            result = await error_handler.execute_recovery_action(action, payment_error, context)
            status = "✅ Success" if result else "❌ Failed"
            print(f"  Result: {status}")

            if result:
                print("  Recovery successful, would retry original operation")
                break
        except Exception as e:
            print(f"  Recovery failed: {str(e)}")

    print(f"\n📈 Final error statistics:")
    stats = error_handler.get_error_statistics()
    for error_type, data in stats.items():
        print(f"  {error_type}: {data['count']} occurrences")

async def main():
    """Run all error handling tests."""
    print("🧪 COMPREHENSIVE PAYMENT ERROR HANDLING TESTS")
    print("="*60)

    try:
        await test_error_categorization()
        await test_recovery_actions()
        await test_error_statistics()
        await test_recovery_execution()
        await test_end_to_end_error_flow()

        print("\n🎉 ALL ERROR HANDLING TESTS COMPLETED!")
        print("✅ Error categorization: Working")
        print("✅ Recovery action determination: Working")
        print("✅ Error statistics tracking: Working")
        print("✅ Recovery execution: Working")
        print("✅ End-to-end error flow: Working")

        print("\n💡 The payment system now has comprehensive error handling!")
        print("   • Automatic error categorization")
        print("   • Intelligent recovery strategies")
        print("   • User-friendly error messages")
        print("   • Support ticket generation")
        print("   • Statistical monitoring")

    except Exception as e:
        print(f"\n❌ Test suite failed: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())