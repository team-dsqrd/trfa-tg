-- Geo-Based Pricing and Paywall Implementation
-- Version: 1.2.0
-- Description: Add geo-based pricing, free credits, and whitelist support

-- Add new fields to users table
ALTER TABLE users
ADD COLUMN IF NOT EXISTS country_code VARCHAR(2),
ADD COLUMN IF NOT EXISTS free_credits_used INTEGER DEFAULT 0 NOT NULL,
ADD COLUMN IF NOT EXISTS payment_method VARCHAR(50),
ADD COLUMN IF NOT EXISTS lifetime_payment_total FLOAT DEFAULT 0 NOT NULL,
ADD COLUMN IF NOT EXISTS last_payment_date TIMESTAMP;

-- Create pricing tiers table
CREATE TABLE IF NOT EXISTS pricing_tiers (
    id SERIAL PRIMARY KEY,
    country_code VARCHAR(10) NOT NULL,  -- Changed from VARCHAR(2) to accommodate 'DEFAULT'
    monthly_price FLOAT NOT NULL,
    pay_per_use_price FLOAT NOT NULL,
    currency VARCHAR(3) NOT NULL,
    region_name VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(country_code)
);

-- Insert default pricing tiers
INSERT INTO pricing_tiers (country_code, monthly_price, pay_per_use_price, currency, region_name)
VALUES
    ('US', 10.00, 1.00, 'USD', 'United States'),
    ('RU', 5.00, 0.50, 'USD', 'Russia'),
    ('UA', 3.00, 0.30, 'USD', 'Ukraine'),
    ('DEFAULT', 10.00, 1.00, 'USD', 'Other Countries')
ON CONFLICT (country_code) DO NOTHING;

-- Create whitelist users table for unlimited free access
CREATE TABLE IF NOT EXISTS whitelist_users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(255) UNIQUE NOT NULL,
    telegram_id BIGINT UNIQUE,
    reason VARCHAR(255),
    added_by VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW() NOT NULL,
    expires_at TIMESTAMP,
    is_active BOOLEAN DEFAULT true NOT NULL
);

-- Add whitelist users (kali_shankar and kpogrebenko)
INSERT INTO whitelist_users (username, reason, added_by)
VALUES
    ('kali_shankar', 'Founder access', 'system'),
    ('kpogrebenko', 'Founder access', 'system')
ON CONFLICT (username) DO NOTHING;

-- Create payments table for tracking all payments
CREATE TABLE IF NOT EXISTS payments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id BIGINT REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    amount FLOAT NOT NULL,
    currency VARCHAR(3) NOT NULL,
    payment_method VARCHAR(50) NOT NULL, -- telegram_stars, stripe, etc.
    payment_type VARCHAR(50) NOT NULL, -- subscription, pay_per_use
    payment_id VARCHAR(255), -- External payment ID from provider
    telegram_payment_charge_id VARCHAR(255), -- Telegram specific
    status VARCHAR(50) NOT NULL, -- pending, completed, failed, refunded
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW() NOT NULL,
    completed_at TIMESTAMP
);

-- Create shared_analyses table for sharing feature
CREATE TABLE IF NOT EXISTS shared_analyses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    analysis_id UUID REFERENCES analyses(id) ON DELETE CASCADE NOT NULL,
    share_code VARCHAR(20) UNIQUE NOT NULL,
    shared_by_user_id BIGINT REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    view_count INTEGER DEFAULT 0 NOT NULL,
    created_at TIMESTAMP DEFAULT NOW() NOT NULL,
    expires_at TIMESTAMP DEFAULT NOW() + INTERVAL '7 days' NOT NULL,
    is_active BOOLEAN DEFAULT true NOT NULL
);

-- Create share_analytics table for tracking sharing performance
CREATE TABLE IF NOT EXISTS share_analytics (
    id BIGSERIAL PRIMARY KEY,
    share_code VARCHAR(20) NOT NULL,
    viewer_telegram_id BIGINT,
    converted_to_user BOOLEAN DEFAULT false,
    viewed_at TIMESTAMP DEFAULT NOW() NOT NULL,
    user_agent TEXT,
    referrer TEXT
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_users_country_code ON users(country_code);
CREATE INDEX IF NOT EXISTS idx_users_free_credits ON users(free_credits_used);
CREATE INDEX IF NOT EXISTS idx_whitelist_username ON whitelist_users(username);
CREATE INDEX IF NOT EXISTS idx_whitelist_telegram_id ON whitelist_users(telegram_id);
CREATE INDEX IF NOT EXISTS idx_payments_user_id ON payments(user_id);
CREATE INDEX IF NOT EXISTS idx_payments_status ON payments(status);
CREATE INDEX IF NOT EXISTS idx_shared_analyses_code ON shared_analyses(share_code);
CREATE INDEX IF NOT EXISTS idx_shared_analyses_expires ON shared_analyses(expires_at);
CREATE INDEX IF NOT EXISTS idx_share_analytics_code ON share_analytics(share_code);

-- Function to check if user has access to analyze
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

    -- Get pricing for user's country
    SELECT * INTO v_pricing
    FROM pricing_tiers
    WHERE country_code = COALESCE(v_user.country_code, 'DEFAULT');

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

-- Function to record free credit usage
CREATE OR REPLACE FUNCTION use_free_credit(p_telegram_id BIGINT)
RETURNS BOOLEAN AS $$
BEGIN
    UPDATE users
    SET free_credits_used = free_credits_used + 1,
        analyses_count = analyses_count + 1,
        daily_analyses_count = daily_analyses_count + 1,
        last_analysis_date = NOW(),
        updated_at = NOW()
    WHERE telegram_id = p_telegram_id
    AND free_credits_used < 1;

    RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

-- Function to create shareable link
CREATE OR REPLACE FUNCTION create_share_link(p_analysis_id UUID, p_user_id BIGINT)
RETURNS VARCHAR AS $$
DECLARE
    v_share_code VARCHAR;
BEGIN
    -- Generate unique share code
    v_share_code := SUBSTRING(MD5(RANDOM()::TEXT || NOW()::TEXT) FOR 8);

    -- Insert share record
    INSERT INTO shared_analyses (analysis_id, share_code, shared_by_user_id)
    VALUES (p_analysis_id, v_share_code, p_user_id);

    RETURN v_share_code;
END;
$$ LANGUAGE plpgsql;

-- Add trigger to update pricing_tiers updated_at
CREATE TRIGGER pricing_tiers_updated_at BEFORE UPDATE ON pricing_tiers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- Add RLS policies
ALTER TABLE pricing_tiers ENABLE ROW LEVEL SECURITY;
ALTER TABLE whitelist_users ENABLE ROW LEVEL SECURITY;
ALTER TABLE payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE shared_analyses ENABLE ROW LEVEL SECURITY;
ALTER TABLE share_analytics ENABLE ROW LEVEL SECURITY;

-- Service role policies (full access)
CREATE POLICY service_role_pricing_tiers ON pricing_tiers FOR ALL USING (true);
CREATE POLICY service_role_whitelist_users ON whitelist_users FOR ALL USING (true);
CREATE POLICY service_role_payments ON payments FOR ALL USING (true);
CREATE POLICY service_role_shared_analyses ON shared_analyses FOR ALL USING (true);
CREATE POLICY service_role_share_analytics ON share_analytics FOR ALL USING (true);