-- TheRedFlagApp Database Schema for Supabase
-- Version: 1.0.0
-- Description: Initial database schema with tables, indexes, and RLS policies

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create users table
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    telegram_id BIGINT UNIQUE NOT NULL,
    username VARCHAR(255),
    first_name VARCHAR(255),
    last_name VARCHAR(255),
    subscription_tier VARCHAR(50) DEFAULT 'free' NOT NULL,
    subscription_expires TIMESTAMP,
    analyses_count INTEGER DEFAULT 0 NOT NULL,
    daily_analyses_count INTEGER DEFAULT 0 NOT NULL,
    last_analysis_date TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP DEFAULT NOW(),
    is_active BOOLEAN DEFAULT true NOT NULL,
    is_banned BOOLEAN DEFAULT false NOT NULL
);

-- Create analyses table
CREATE TABLE IF NOT EXISTS analyses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id BIGINT REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    nickname VARCHAR(100) NOT NULL,
    risk_level VARCHAR(20) NOT NULL CHECK (risk_level IN ('HIGH', 'MEDIUM', 'LOW')),
    confidence_score FLOAT,
    analysis_json JSONB NOT NULL,
    facial_structure TEXT,
    eyes_expression TEXT,
    behavioral_indicators TEXT,
    cautionary_advice TEXT,
    keywords JSONB,
    image_hash VARCHAR(64),
    processing_time_ms INTEGER,
    model_version VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW() NOT NULL
);

-- Create feedback table
CREATE TABLE IF NOT EXISTS feedback (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    message TEXT NOT NULL,
    category VARCHAR(50),
    status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT NOW() NOT NULL
);

-- Create feature_flags table
CREATE TABLE IF NOT EXISTS feature_flags (
    feature_name VARCHAR(100) PRIMARY KEY,
    enabled BOOLEAN DEFAULT false NOT NULL,
    rollout_percentage INTEGER DEFAULT 0 NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Create rate_limits table
CREATE TABLE IF NOT EXISTS rate_limits (
    id BIGSERIAL PRIMARY KEY,
    telegram_id BIGINT NOT NULL,
    window_start TIMESTAMP NOT NULL,
    window_type VARCHAR(20) NOT NULL CHECK (window_type IN ('hourly', 'daily')),
    request_count INTEGER DEFAULT 0 NOT NULL,
    created_at TIMESTAMP DEFAULT NOW() NOT NULL
);

-- Create subscriptions table
CREATE TABLE IF NOT EXISTS subscriptions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id BIGINT REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    plan_type VARCHAR(50) NOT NULL,
    amount FLOAT NOT NULL,
    currency VARCHAR(10) DEFAULT 'USD' NOT NULL,
    payment_provider VARCHAR(50),
    payment_id VARCHAR(255),
    status VARCHAR(50) NOT NULL,
    started_at TIMESTAMP NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    cancelled_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW() NOT NULL
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_users_telegram_id ON users(telegram_id);
CREATE INDEX IF NOT EXISTS idx_users_subscription ON users(subscription_tier, subscription_expires);
CREATE INDEX IF NOT EXISTS idx_analyses_user_created ON analyses(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_analyses_risk_level ON analyses(risk_level);
CREATE INDEX IF NOT EXISTS idx_rate_limits_telegram_window ON rate_limits(telegram_id, window_start);
CREATE INDEX IF NOT EXISTS idx_feedback_status ON feedback(status);
CREATE INDEX IF NOT EXISTS idx_subscriptions_user ON subscriptions(user_id);
CREATE INDEX IF NOT EXISTS idx_subscriptions_status ON subscriptions(status);

-- Create updated_at trigger function
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply updated_at triggers
CREATE TRIGGER users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER feature_flags_updated_at BEFORE UPDATE ON feature_flags
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- Row Level Security (RLS) Policies
-- Note: These need to be adjusted based on your authentication strategy

-- Enable RLS on all tables
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE analyses ENABLE ROW LEVEL SECURITY;
ALTER TABLE feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE rate_limits ENABLE ROW LEVEL SECURITY;
ALTER TABLE subscriptions ENABLE ROW LEVEL SECURITY;

-- Create service role policies (full access for service role)
CREATE POLICY service_role_users ON users FOR ALL USING (true);
CREATE POLICY service_role_analyses ON analyses FOR ALL USING (true);
CREATE POLICY service_role_feedback ON feedback FOR ALL USING (true);
CREATE POLICY service_role_rate_limits ON rate_limits FOR ALL USING (true);
CREATE POLICY service_role_subscriptions ON subscriptions FOR ALL USING (true);

-- Create database functions for common operations

-- Function to get user by telegram_id
CREATE OR REPLACE FUNCTION get_user_by_telegram_id(p_telegram_id BIGINT)
RETURNS TABLE (
    id BIGINT,
    telegram_id BIGINT,
    username VARCHAR,
    subscription_tier VARCHAR,
    is_premium BOOLEAN,
    analyses_count INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        u.id,
        u.telegram_id,
        u.username,
        u.subscription_tier,
        CASE 
            WHEN u.subscription_tier != 'free' AND u.subscription_expires > NOW() 
            THEN true 
            ELSE false 
        END as is_premium,
        u.analyses_count
    FROM users u
    WHERE u.telegram_id = p_telegram_id;
END;
$$ LANGUAGE plpgsql;

-- Function to check daily rate limit
CREATE OR REPLACE FUNCTION check_daily_rate_limit(p_telegram_id BIGINT)
RETURNS INTEGER AS $$
DECLARE
    v_count INTEGER;
    v_limit INTEGER := 3; -- Free tier limit
    v_user_tier VARCHAR;
BEGIN
    -- Check if user is premium
    SELECT subscription_tier INTO v_user_tier
    FROM users
    WHERE telegram_id = p_telegram_id;
    
    IF v_user_tier IS NOT NULL AND v_user_tier != 'free' THEN
        RETURN 999; -- Unlimited for premium
    END IF;
    
    -- Count today's requests
    SELECT COALESCE(SUM(request_count), 0) INTO v_count
    FROM rate_limits
    WHERE telegram_id = p_telegram_id
    AND window_type = 'daily'
    AND window_start >= DATE_TRUNC('day', NOW());
    
    RETURN GREATEST(0, v_limit - v_count);
END;
$$ LANGUAGE plpgsql;

-- Function to clean up old rate limits
CREATE OR REPLACE FUNCTION cleanup_old_rate_limits()
RETURNS void AS $$
BEGIN
    DELETE FROM rate_limits 
    WHERE window_start < NOW() - INTERVAL '7 days';
END;
$$ LANGUAGE plpgsql;

-- Function to get user statistics
CREATE OR REPLACE FUNCTION get_user_statistics(p_user_id BIGINT)
RETURNS TABLE (
    total_analyses INTEGER,
    high_risk_count INTEGER,
    medium_risk_count INTEGER,
    low_risk_count INTEGER,
    avg_confidence FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COUNT(*)::INTEGER as total_analyses,
        COUNT(CASE WHEN risk_level = 'HIGH' THEN 1 END)::INTEGER as high_risk_count,
        COUNT(CASE WHEN risk_level = 'MEDIUM' THEN 1 END)::INTEGER as medium_risk_count,
        COUNT(CASE WHEN risk_level = 'LOW' THEN 1 END)::INTEGER as low_risk_count,
        AVG(confidence_score) as avg_confidence
    FROM analyses
    WHERE user_id = p_user_id;
END;
$$ LANGUAGE plpgsql;

-- Create a scheduled job to clean up old data (requires pg_cron extension)
-- Note: This needs to be set up in Supabase dashboard or via API
-- SELECT cron.schedule('cleanup-rate-limits', '0 3 * * *', 'SELECT cleanup_old_rate_limits();');

-- Insert default feature flags
INSERT INTO feature_flags (feature_name, enabled, description) VALUES
    ('voice_analysis', false, 'Enable voice note analysis feature'),
    ('community_features', false, 'Enable community discussion features'),
    ('pdf_export', false, 'Enable PDF export of analysis reports'),
    ('real_time_updates', true, 'Enable real-time analysis updates'),
    ('image_storage', true, 'Use Supabase Storage for temporary image storage')
ON CONFLICT (feature_name) DO NOTHING;

-- Grant necessary permissions (adjust based on your Supabase setup)
GRANT USAGE ON SCHEMA public TO anon, authenticated;
GRANT ALL ON ALL TABLES IN SCHEMA public TO service_role;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO anon, authenticated, service_role;