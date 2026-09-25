# Trend-to-Stock Analyzer Pro v3.0 📊

**Investment Banking Grade Analysis with AI Research Integration**

Transform trending topics into actionable stock analysis with real-time research, multi-LLM support, social sentiment tracking, and professional-quality reports.

## Sample output

The analyzer finds a trending topic, maps it to public companies, pulls market data, and writes a research-style Word report. Example: [`examples/sample_report_NVIDIA_AI_chips.docx`](examples/sample_report_NVIDIA_AI_chips.docx).

| Risk vs. return | Signal analysis |
|---|---|
| ![Risk vs. return](docs/images/risk_return_matrix.png) | ![Signal analysis](docs/images/signal_analysis.png) |

## 🚀 Features

### AI Research Integration
- **Perplexity Pro API**: Real-time web research with citations
- **OpenAI GPT-4**: Advanced analysis and thesis generation  
- **Anthropic Claude**: Nuanced financial analysis
- **Fallback modes**: Works without any API keys (limited features)

### Real-Time Data Sources
- **Yahoo Finance**: Stock prices, fundamentals, technicals
- **Google Trends**: Search interest and momentum
- **Twitter/X**: Social sentiment (with API key)
- **Reddit**: Community sentiment from finance subreddits
- **StockTwits**: Trader sentiment and mentions
- **RSS News**: News sentiment analysis

### Technical Analysis
- Moving averages (SMA 20/50/200, EMA 12/26)
- RSI, MACD, ATR indicators
- Support/resistance levels
- Volume analysis
- Volatility metrics
- Automated signal generation

### Risk Assessment
- Multi-factor risk scoring
- Volatility risk
- Liquidity risk
- Fundamental risk
- Sentiment risk
- Scenario analysis (bull/base/bear cases)

### Professional Reports
- Investment banking quality Word documents
- Executive summaries
- Technical charts and visualizations
- Risk assessment matrices
- Investment recommendations
- Full disclaimer and disclosures

## 📋 Prerequisites

- Python 3.9+
- At least one AI API key (recommended: Perplexity Pro)

## ⚡ Quick Start

```bash
# Clone and setup
git clone https://github.com/yourusername/trend-stock-analyzer-pro.git
cd trend-stock-analyzer-pro

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure API keys
cp .env.example .env
# Edit .env with your API keys

# Run analysis
python trend_analyzer_pro.py
```

## 🔑 API Keys Setup

### Perplexity Pro (Recommended)
Best for real-time research with web citations.

1. Go to [Perplexity API Settings](https://www.perplexity.ai/settings/api)
2. Generate an API key
3. Add to `.env`: `PERPLEXITY_API_KEY=pplx-xxxxx`

**Pricing**: ~$0.005 per request, $20/month Pro subscription includes API credits

### OpenAI (Optional)
For GPT-4 powered analysis.

1. Go to [OpenAI Platform](https://platform.openai.com/api-keys)
2. Create an API key
3. Add to `.env`: `OPENAI_API_KEY=sk-xxxxx`

### Twitter/X API (Optional)
For real-time social sentiment.

1. Apply at [Twitter Developer Portal](https://developer.twitter.com/)
2. Get Bearer Token
3. Add to `.env`: `TWITTER_BEARER_TOKEN=xxxxx`

## 📊 Usage Examples

### Basic Analysis
```python
from trend_analyzer_pro import TrendAnalyzerPro

analyzer = TrendAnalyzerPro()
report = analyzer.analyze_trend("NVIDIA AI chips demand")
analyzer.print_report(report)
```

### Generate IB-Quality Report
```python
from trend_analyzer_pro import TrendAnalyzerPro
from ib_report_generator import IBReportGenerator

analyzer = TrendAnalyzerPro()
report = analyzer.analyze_trend("Ozempic weight loss trend", deep_research=True)

generator = IBReportGenerator()
doc_path = generator.generate_report(report)
print(f"Report saved: {doc_path}")
```

### Analyze Multiple Trends
```python
trends = [
    "NVIDIA AI chips",
    "Ozempic weight loss",
    "Apple Vision Pro",
    "GTA 6 release"
]

for trend in trends:
    report = analyzer.analyze_trend(trend)
    generator.generate_report(report)
```

## 📁 Project Structure

```
trend-stock-analyzer-pro/
├── trend_analyzer_pro.py    # Main analysis engine
├── ib_report_generator.py   # Word document generator
├── requirements.txt         # Dependencies
├── .env.example            # Environment template
├── README.md               # This file
├── data/                   # Database storage
│   └── trend_analyzer_pro.db
├── reports/                # Generated reports
│   ├── charts/            # Analysis charts
│   └── *.docx             # Word documents
└── logs/                   # Application logs
```

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    TrendAnalyzerPro                         │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  Perplexity  │  │   OpenAI    │  │  Anthropic   │      │
│  │  Research    │  │   GPT-4     │  │   Claude     │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│         │                 │                 │               │
│         └─────────────────┼─────────────────┘               │
│                           ▼                                 │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              AI Research Aggregator                   │  │
│  └──────────────────────────────────────────────────────┘  │
│                           │                                 │
│         ┌─────────────────┼─────────────────┐              │
│         ▼                 ▼                 ▼              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  Technical   │  │ Fundamental  │  │   Social     │     │
│  │  Analyzer    │  │  Analyzer    │  │  Sentiment   │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│         │                 │                 │              │
│         └─────────────────┼─────────────────┘              │
│                           ▼                                │
│  ┌──────────────────────────────────────────────────────┐ │
│  │              Risk Assessment Engine                   │ │
│  └──────────────────────────────────────────────────────┘ │
│                           │                                │
│                           ▼                                │
│  ┌──────────────────────────────────────────────────────┐ │
│  │           IB Report Generator (Word)                  │ │
│  └──────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

## 💡 Tips for Best Results

### Perplexity Research
- Use specific, detailed trend queries
- Include timeframes when relevant ("Q4 2024 iPhone sales")
- Combine with company names for targeted research

### Cost Optimization
- Set `deep_research=False` for quick scans
- Use caching (built-in SQLite)
- Batch similar trends together

### Report Quality
- Ensure multiple data sources are available
- Allow AI research for investment thesis
- Review and customize generated reports

## ⚠️ Limitations

- **API Rate Limits**: Perplexity ~600/month on Pro plan
- **Twitter API**: Requires approved developer account
- **Real-time Data**: Some delays in stock data (15-20 min)
- **AI Accuracy**: Always verify AI-generated insights

## 🔮 Roadmap

- [ ] Real-time X/Twitter streaming
- [ ] Options flow analysis
- [ ] Earnings calendar integration
- [ ] Email/SMS alerts
- [ ] Web dashboard (Streamlit/Gradio)
- [ ] Backtesting framework
- [ ] PDF report generation
- [ ] Multi-language support

## 📜 License

MIT License - See [LICENSE](LICENSE)

## ⚠️ Disclaimer

**This tool is for informational purposes only.**

- Not financial advice
- Not a recommendation to buy/sell securities
- Past performance ≠ future results
- Always do your own research
- Consult qualified financial advisors

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Commit changes
4. Push to branch
5. Open Pull Request

## 📞 Support

- GitHub Issues for bugs/features
- Discussions for questions

---

Built with ❤️ for quantitative analysis

⭐ Star this repo if you find it useful!
