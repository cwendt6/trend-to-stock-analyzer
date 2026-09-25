# 🚀 Quick Start Guide - Trend Analyzer v3.0

## ⚡ Start in 30 Seconds

```bash
cd trend-to-stock-analyzer
python auto_analyzer.py --quick
```

**That's it!** Wait 2-3 minutes and you'll have professional investment reports.

---

## 📊 What Just Happened?

1. ✅ Discovered trending topics from Reddit, Google Trends, news
2. ✅ Identified investable trends (filtered to business/finance)
3. ✅ Analyzed each trend and mapped to stocks
4. ✅ Generated professional IB-quality Word reports

**Check Results:** Open `reports/` folder

---

## 🎯 Three Main Commands

### 1. Automatic Discovery (Recommended)
```bash
python auto_analyzer.py --quick        # 3 trends, ~2 min
python auto_analyzer.py                # 5 trends, ~4 min
python auto_analyzer.py --max-trends 10  # 10 trends, ~8 min
```

### 2. Manual Analysis
```bash
python main.py "NVIDIA AI chips"
python main.py "Tesla Cybertruck"
python main.py "Apple Vision Pro"
```

### 3. With AI Research (Requires API Keys)
```bash
python auto_analyzer.py --deep-research
```

---

## 🔑 Want AI Features? (Optional)

### Setup in 5 Minutes:

1. **Get Perplexity Pro** ($20/month)
   - https://www.perplexity.ai/settings/api
   - Generate API key

2. **Configure .env**
   ```bash
   cp .env.example .env
   nano .env  # Add: PERPLEXITY_API_KEY=pplx-your-key
   ```

3. **Test**
   ```bash
   python main.py --demo
   ```
   Look for ✅ Connected next to Perplexity

4. **Run with AI**
   ```bash
   python auto_analyzer.py --deep-research
   ```

**Full instructions:** See `API_SETUP_GUIDE.md`

---

## 📁 Where Are My Reports?

```bash
cd reports/
ls -lt  # See latest reports
open IB_Report_Pro_*.docx  # Open in Word
```

Reports are ~150KB with 15-20 pages including:
- Executive summary
- Company analysis
- Price targets
- Risk assessment
- Professional charts
- Investment recommendations

---

## 🎓 Learning Path

**Today (5 minutes):**
```bash
python auto_analyzer.py --quick
```
Review the generated reports.

**This Week (30 minutes):**
- Read `COMPLETE_SETUP_SUMMARY.md`
- Try manual analysis with different trends
- Decide if you want API keys

**Next Week:**
- Get Perplexity API key
- Run with deep research
- Compare report quality

---

## 📚 Documentation

| File | Purpose |
|------|---------|
| `QUICK_START.md` | This file - Get started fast |
| `COMPLETE_SETUP_SUMMARY.md` | Complete overview |
| `UPGRADE_GUIDE.md` | All features explained |
| `API_SETUP_GUIDE.md` | API key setup |

---

## 🐛 Troubleshooting

**"No trends discovered"**
- Check internet connection
- Google Trends may be rate-limiting (wait 1 hour)

**"No reports generated"**
```bash
pip install python-docx matplotlib seaborn
```

**"Charts missing"**
```bash
pip install --upgrade matplotlib numpy
```

---

## 💡 Quick Tips

1. **Best Time:** Run in morning before market open
2. **Save Time:** Use `--quick` for daily scans
3. **Deep Research:** Use `--deep-research` for important decisions
4. **Batch Process:** Analyze multiple trends together
5. **Track Results:** Keep reports to see what worked

---

## 🎯 Example Daily Workflow

```bash
# Morning routine (2 minutes)
cd trend-to-stock-analyzer
python auto_analyzer.py --quick

# Review reports over coffee
open reports/*.docx

# Make investment decisions
# 💰💰💰
```

---

## ✅ That's All You Need!

The system is ready. Just run:

```bash
python auto_analyzer.py --quick
```

For everything else, see `COMPLETE_SETUP_SUMMARY.md`

**Happy analyzing!** 📊🚀
