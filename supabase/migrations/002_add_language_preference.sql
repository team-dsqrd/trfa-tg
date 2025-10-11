-- Add language preference to users table
-- Version: 1.1.0
-- Description: Add language preference field for multi-language support

-- Add language column to users table
ALTER TABLE users
ADD COLUMN IF NOT EXISTS language VARCHAR(5) DEFAULT 'en' NOT NULL;

-- Add constraint to ensure valid language codes
ALTER TABLE users
ADD CONSTRAINT valid_language CHECK (language IN ('en', 'uk', 'ru'));

-- Create index for language statistics
CREATE INDEX IF NOT EXISTS idx_users_language ON users(language);

-- Update existing users to have default language set
UPDATE users
SET language = 'en'
WHERE language IS NULL;

-- Add comment for documentation
COMMENT ON COLUMN users.language IS 'User preferred language: en (English), uk (Ukrainian), ru (Russian)';

-- Create function to update user language preference
CREATE OR REPLACE FUNCTION update_user_language(p_telegram_id BIGINT, p_language VARCHAR)
RETURNS BOOLEAN AS $$
BEGIN
    UPDATE users
    SET language = p_language,
        updated_at = NOW()
    WHERE telegram_id = p_telegram_id;

    RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

-- Create function to get user language
CREATE OR REPLACE FUNCTION get_user_language(p_telegram_id BIGINT)
RETURNS VARCHAR AS $$
DECLARE
    v_language VARCHAR;
BEGIN
    SELECT language INTO v_language
    FROM users
    WHERE telegram_id = p_telegram_id;

    -- Return default language if user not found
    RETURN COALESCE(v_language, 'en');
END;
$$ LANGUAGE plpgsql;