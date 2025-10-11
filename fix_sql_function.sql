-- Fix the ambiguous column reference in check_user_access function
CREATE OR REPLACE FUNCTION check_user_access(p_telegram_id BIGINT, p_username VARCHAR DEFAULT NULL)
RETURNS TABLE (
    has_access BOOLEAN,
    access_reason VARCHAR,
    remaining_free_credits INTEGER,
    is_whitelisted BOOLEAN,
    is_premium BOOLEAN,
    country_code VARCHAR,
    pricing JSONB
) AS $$
DECLARE
    v_user RECORD;
    v_whitelisted BOOLEAN;
    v_pricing RECORD;
    v_has_access BOOLEAN;
    v_reason VARCHAR;
    v_remaining_credits INTEGER;
BEGIN
    -- Get user data
    SELECT * INTO v_user
    FROM users
    WHERE telegram_id = p_telegram_id;

    -- Check whitelist
    SELECT EXISTS(
        SELECT 1 FROM whitelist_users
        WHERE (telegram_id = p_telegram_id OR username = p_username)
        AND is_active = true
        AND (expires_at IS NULL OR expires_at > NOW())
    ) INTO v_whitelisted;

    -- Get pricing for user's country (fix ambiguity by using table alias)
    SELECT pt.* INTO v_pricing
    FROM pricing_tiers pt
    WHERE pt.country_code = COALESCE(v_user.country_code, 'DEFAULT');

    -- Determine access
    IF v_whitelisted THEN
        v_has_access := true;
        v_reason := 'whitelisted';
        v_remaining_credits := 999; -- Unlimited
    ELSIF v_user.subscription_tier != 'free' AND
          v_user.subscription_expires > NOW() THEN
        v_has_access := true;
        v_reason := 'premium_subscription';
        v_remaining_credits := 999; -- Unlimited
    ELSIF v_user.free_credits_used < 1 THEN
        v_has_access := true;
        v_reason := 'free_credit';
        v_remaining_credits := 1 - v_user.free_credits_used;
    ELSE
        v_has_access := false;
        v_reason := 'payment_required';
        v_remaining_credits := 0;
    END IF;

    RETURN QUERY SELECT
        v_has_access,
        v_reason,
        v_remaining_credits,
        v_whitelisted,
        (v_user.subscription_tier != 'free' AND v_user.subscription_expires > NOW()),
        v_user.country_code,
        jsonb_build_object(
            'monthly_price', v_pricing.monthly_price,
            'pay_per_use_price', v_pricing.pay_per_use_price,
            'currency', v_pricing.currency
        );
END;
$$ LANGUAGE plpgsql;