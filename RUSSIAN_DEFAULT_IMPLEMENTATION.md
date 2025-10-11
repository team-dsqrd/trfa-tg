# Russian Language Default Implementation

## Overview
TheRedFlagApp bot has been configured to **always use Russian language** and the **bot_RU.md** system prompt for all analyses, regardless of user language selection.

## Changes Implemented

### 1. GPT Analyzer (`bot/analysis/gpt_analyzer.py`)
- **Force Russian Prompt**: The analyzer now always loads `bot_RU.md` regardless of the language parameter
- Line 57: `system_prompt = load_system_prompt('ru')  # Always load Russian prompt`
- Enhanced logging to show Russian is being forced

### 2. Message Handler (`bot/handlers/messages.py`)
- **Force Russian in Analysis**: Always passes `'ru'` to the GPT analyzer
- Line 224: `language='ru'  # Force Russian prompt`
- All analyses now use Russian prompt regardless of user preference
- Default language changed from 'en' to 'ru' for new users

### 3. Prompts Loader (`bot/analysis/prompts.py`)
- **Default to Russian**: Changed default parameter from 'en' to 'ru'
- Line 15: `def load_system_prompt(language: str = 'ru') -> str:`

### 4. All Handler Files
Updated default language fallback from 'en' to 'ru' in:
- `bot/handlers/commands.py`
- `bot/handlers/callbacks.py`
- `bot/handlers/messages.py`
- `bot/handlers/payments.py`

## How It Works Now

1. **User Selection Ignored for Analysis**
   - Users can still select their UI language preference
   - But ALL analyses use bot_RU.md prompt
   - Analysis output is always in Russian

2. **Logging Shows Forced Russian**
   ```json
   {
     "event": "Loading Russian prompt (forced)",
     "requested_language": "en",
     "actual_language": "ru",
     "prompt_file": "bot_RU.md"
   }
   ```

3. **Default for New Users**
   - New users default to Russian ('ru')
   - All fallbacks use 'ru' instead of 'en'

## Key Files Modified

| File | Changes |
|------|---------|
| `bot/analysis/gpt_analyzer.py` | Force loads 'ru' prompt |
| `bot/handlers/messages.py` | Passes 'ru' to analyzer, defaults to 'ru' |
| `bot/analysis/prompts.py` | Default parameter is 'ru' |
| `bot/handlers/commands.py` | Default language is 'ru' |
| `bot/handlers/callbacks.py` | Default language is 'ru' |
| `bot/handlers/payments.py` | Default language is 'ru' |

## Testing

When any user sends a photo:
1. Check logs for: `"Loading Russian prompt (forced)"`
2. Analysis will be in Russian using bot_RU.md
3. Look for: `"analysis_language": "ru"`

## Important Notes

- **UI vs Analysis**: UI messages can still be multilingual, but analysis is Russian-only
- **Database**: User language preference is still stored but ignored for analysis
- **Migration Issue**: The database migrations for language column need to be applied separately

## Rollback Instructions

To revert to language-specific prompts:
1. In `gpt_analyzer.py`: Change `load_system_prompt('ru')` back to `load_system_prompt(language)`
2. In `messages.py`: Change `language='ru'` back to `language=user_lang`
3. Change all `'ru'` defaults back to `'en'` throughout the codebase

## Verification

The bot is now running with these changes. To verify:
1. Send a photo to the bot
2. Check logs for "Russian prompt (forced)"
3. Verify analysis output is in Russian
4. Confirm bot_RU.md is being used