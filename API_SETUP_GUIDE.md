# API Setup Guide - Perplexity & Claude

## 🔑 Step 1: Get Your Perplexity Pro API Key

### What You Need:
- Perplexity Pro subscription ($20/month)
- API access enabled

### Setup Steps:

1. **Subscribe to Perplexity Pro**
   - Go to: https://www.perplexity.ai/
   - Click on your profile → "Upgrade to Pro"
   - Subscribe for $20/month

2. **Enable API Access**
   - Go to: https://www.perplexity.ai/settings/api
   - Or navigate: Profile → Settings → API
   - Click "Generate API Key"

3. **Copy Your API Key**
   - It will look like: `pplx-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx`
   - **Important**: Save this immediately - you won't see it again!

4. **Check Your Credits**
   - Pro subscription includes API credits
   - Each request costs ~$0.005 (half a cent)
   - Monitor usage at: https://www.perplexity.ai/settings/api

### Pricing:
- **Base**: $20/month Pro subscription
- **API Calls**: ~600 requests included, then pay-per-use
- **Models Available**:
  - `sonar-pro` (recommended) - Best for research with citations
  - `sonar` - Standard version

---

## 🤖 Step 2: Get Your Anthropic Claude API Key

### What You Need:
- Anthropic account (free to create)
- Credit card for pay-as-you-go billing

### Setup Steps:

1. **Create Anthropic Account**
   - Go to: https://console.anthropic.com/
   - Click "Sign Up"
   - Use email or Google to register

2. **Add Billing Information**
   - Go to: https://console.anthropic.com/settings/billing
   - Add a credit card
   - Set spending limits (recommended: $10-50/month to start)

3. **Generate API Key**
   - Go to: https://console.anthropic.com/settings/keys
   - Click "Create Key"
   - Name it (e.g., "Trend Analyzer")
   - Copy the key - it looks like: `sk-ant-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx`

4. **Check Available Models**
   - Our system uses: `claude-sonnet-5-6`
   - Set `ANTHROPIC_MODEL` in `.env` to use another one

### Pricing (Pay-per-use):
- **Claude Sonnet 5.6**:
  - Input: $2 per million tokens (~$0.002 per 1000 tokens)
  - Output: $10 per million tokens (~$0.01 per 1000 tokens)
- **Typical Analysis**: ~$0.05-0.15 per trend
- **Monthly Budget**: $20-50 for moderate use

---

## 💾 Step 3: Configure Your .env File

### Create .env file:

```bash
cd trend-to-stock-analyzer
cp .env.example .env
```

### Edit .env file:

```bash
# Open in your preferred editor
nano .env
# or
code .env
# or
open -e .env
```

### Add your API keys:

```env
# Perplexity Pro API
PERPLEXITY_API_KEY=pplx-your-actual-key-here

# Anthropic Claude API
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here

# Optional: Twitter API (if you have it)
TWITTER_BEARER_TOKEN=

# Optional: OpenAI (if you prefer OpenAI)
OPENAI_API_KEY=
```

### Save and close the file

---

## ✅ Step 4: Verify Your Setup

### Test Perplexity Connection:

```bash
cd trend-to-stock-analyzer
python3 -c "
import os
from dotenv import load_dotenv
load_dotenv()

key = os.getenv('PERPLEXITY_API_KEY', '')
if key and key.startswith('pplx-'):
    print('✅ Perplexity API key configured!')
else:
    print('❌ Perplexity API key not found or invalid')
"
```

### Test Claude Connection:

```bash
python3 -c "
import os
from dotenv import load_dotenv
load_dotenv()

key = os.getenv('ANTHROPIC_API_KEY', '')
if key and key.startswith('sk-ant-'):
    print('✅ Anthropic Claude API key configured!')
else:
    print('❌ Anthropic Claude API key not found or invalid')
"
```

### Test Full System:

```bash
python main.py --demo
```

Look for:
```
🔌 Service Status:
  ✅ Connected      Perplexity Pro       Real-time research with citations
  ✅ Connected      Anthropic Claude     Nuanced financial reasoning
```

---

## 💰 Cost Estimation

### Monthly Usage Examples:

| Usage Level | Trends/Month | Perplexity Cost | Claude Cost | Total |
|-------------|--------------|-----------------|-------------|-------|
| Light       | 10-20        | $20 (Pro)       | $2-5        | ~$25  |
| Moderate    | 50-100       | $20 (Pro)       | $10-20      | ~$35  |
| Heavy       | 200+         | $20 + overage   | $30-50      | ~$70  |

### Cost Optimization Tips:
1. Use `deep_research=False` for quick scans
2. Batch similar trends together
3. Cache results (built-in to our system)
4. Set Claude API spending limits
5. Monitor Perplexity credit usage

---

## 🔐 Security Best Practices

1. **Never commit .env to git**
   - Already in `.gitignore`
   - Double-check: `git status` should not show `.env`

2. **Rotate keys periodically**
   - Every 3-6 months
   - Immediately if exposed

3. **Set spending limits**
   - Perplexity: Monitor in dashboard
   - Claude: Set in billing settings

4. **Keep backups**
   - Save keys in password manager
   - Don't store in plain text files

---

## 🆘 Troubleshooting

### "API key not configured"
- Check `.env` file exists in project root
- Check key format (should start with `pplx-` or `sk-ant-`)
- Check no extra spaces or quotes around keys

### "API rate limit exceeded"
- Perplexity: Wait 1 hour or upgrade plan
- Claude: Check spending limits in console

### "Invalid API key"
- Regenerate key in respective console
- Update `.env` file
- Restart Python script

### "Module 'dotenv' not found"
```bash
pip install python-dotenv
```

---

## 📊 What Changes After Setup

### Before (Free Mode):
- ❌ No AI research
- ❌ No investment thesis
- ❌ Basic mapping only
- ✅ Technical analysis
- ✅ Social sentiment

### After (With API Keys):
- ✅ Real-time web research with citations (Perplexity)
- ✅ AI-generated investment thesis (Claude)
- ✅ Company deep-dive analysis (Perplexity)
- ✅ Nuanced risk assessment (Claude)
- ✅ Cross-validated insights (Multi-LLM)
- ✅ Everything from free mode

---

## 🎯 Next Steps

1. ✅ Get API keys from Perplexity and Anthropic
2. ✅ Configure `.env` file
3. ✅ Run verification tests
4. 🚀 Try your first deep research analysis:
   ```bash
   python main.py "artificial intelligence chips"
   ```

5. 📊 Compare reports with/without deep research

---

## 📞 Support Links

- **Perplexity**: https://www.perplexity.ai/settings/api
- **Anthropic**: https://console.anthropic.com/
- **Perplexity Docs**: https://docs.perplexity.ai/
- **Anthropic Docs**: https://docs.anthropic.com/

---

**Ready to supercharge your trend analysis!** 🚀
