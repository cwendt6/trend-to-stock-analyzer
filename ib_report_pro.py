"""
Professional Investment Banking Report Generator
Goldman Sachs / Morgan Stanley Style Reports

Features:
- Multi-page executive summary
- Detailed company profiles
- Valuation analysis with price targets
- Risk matrices and scenario analysis
- Professional charts and tables
- Investment recommendations with rationale
"""

import os
import logging
from datetime import datetime
from typing import Optional, List, Dict
import warnings
warnings.filterwarnings('ignore')

try:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_PARAGRAPH_ALIGNMENT
    from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
    from docx.enum.style import WD_STYLE_TYPE
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    from matplotlib.gridspec import GridSpec
    import numpy as np
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False


class IBReportPro:
    """Professional Investment Banking Report Generator"""

    def __init__(self, output_dir: str = "reports"):
        self.output_dir = output_dir
        self.charts_dir = f"{output_dir}/charts"
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.charts_dir, exist_ok=True)
        self.logger = logging.getLogger(__name__)

        # Professional color scheme (Goldman Sachs inspired)
        self.colors = {
            'primary': RGBColor(0, 51, 102),        # Navy blue
            'secondary': RGBColor(100, 100, 100),   # Dark gray
            'accent': RGBColor(0, 112, 192),        # Blue
            'positive': RGBColor(34, 139, 34),      # Forest green
            'negative': RGBColor(178, 34, 34),      # Fire brick red
            'warning': RGBColor(255, 140, 0),       # Dark orange
            'neutral': RGBColor(128, 128, 128),     # Gray
            'light_bg': RGBColor(242, 242, 242),    # Light gray
        }

    def generate_report(self, report) -> Optional[str]:
        """Generate comprehensive professional report"""
        if not DOCX_AVAILABLE:
            self.logger.error("python-docx not available")
            return None

        self.logger.info("📄 Generating professional IB report...")

        doc = Document()
        self._setup_styles(doc)

        # Generate all charts first
        charts = self._generate_professional_charts(report)

        # Document structure
        self._add_cover_page(doc, report)
        self._add_table_of_contents(doc)
        self._add_executive_summary(doc, report, charts)
        self._add_investment_thesis(doc, report)
        self._add_trend_overview(doc, report, charts)
        self._add_company_deep_dives(doc, report, charts)
        self._add_valuation_analysis(doc, report, charts)
        self._add_risk_analysis(doc, report, charts)
        self._add_recommendations(doc, report)
        self._add_appendix(doc, report)
        self._add_disclaimer(doc)

        # Save
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_name = "".join(c if c.isalnum() else "_" for c in report.trend[:30])
        filename = f"{self.output_dir}/IB_Report_Pro_{safe_name}_{timestamp}.docx"

        doc.save(filename)
        self.logger.info(f"✅ Report saved: {filename}")
        return filename

    def _setup_styles(self, doc):
        """Setup professional document styles"""
        # This would customize styles - keeping simple for now
        pass

    def _add_cover_page(self, doc, report):
        """Add professional cover page"""
        # Logo placeholder
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for _ in range(5):
            doc.add_paragraph()

        # Report type
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("EQUITY RESEARCH REPORT")
        run.font.size = Pt(12)
        run.font.color.rgb = self.colors['secondary']
        run.bold = True

        doc.add_paragraph()

        # Main title
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(report.trend.upper())
        run.font.size = Pt(32)
        run.font.color.rgb = self.colors['primary']
        run.bold = True

        doc.add_paragraph()

        # Subtitle
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("Trend-to-Stock Investment Analysis")
        run.font.size = Pt(18)
        run.font.color.rgb = self.colors['secondary']

        for _ in range(8):
            doc.add_paragraph()

        # Report metadata table
        table = doc.add_table(rows=5, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        metadata = [
            ("Report Date:", datetime.now().strftime("%B %d, %Y")),
            ("Companies Analyzed:", str(len(report.mapped_companies))),
            ("Analysis Type:", "Comprehensive Trend Analysis"),
            ("Confidence Level:", f"{report.mapped_companies[0].confidence_score:.0%}" if report.mapped_companies else "N/A"),
            ("Report Version:", "v3.0 Professional")
        ]

        for i, (label, value) in enumerate(metadata):
            table.rows[i].cells[0].text = label
            table.rows[i].cells[1].text = value
            table.rows[i].cells[0].paragraphs[0].runs[0].font.bold = True

        doc.add_page_break()

    def _add_table_of_contents(self, doc):
        """Add table of contents"""
        doc.add_heading('Table of Contents', level=1)

        toc_items = [
            ("1", "Executive Summary", "3"),
            ("2", "Investment Thesis", "5"),
            ("3", "Trend Overview & Market Analysis", "7"),
            ("4", "Company Deep Dives", "10"),
            ("5", "Valuation Analysis & Price Targets", "15"),
            ("6", "Risk Assessment & Scenario Analysis", "18"),
            ("7", "Investment Recommendations", "20"),
            ("8", "Appendix", "22"),
            ("9", "Disclaimer", "24"),
        ]

        for section, title, page in toc_items:
            p = doc.add_paragraph()
            p.add_run(f"{section}. {title}").bold = True
            p.add_run("." * (60 - len(section) - len(title)))
            p.add_run(page)

        doc.add_page_break()

    def _add_executive_summary(self, doc, report, charts):
        """Add comprehensive executive summary"""
        doc.add_heading('Executive Summary', level=1)

        # Summary box
        p = doc.add_paragraph()
        p.add_run("Report Synopsis").bold = True
        p.paragraph_format.space_after = Pt(6)

        summary_text = f"""
This report analyzes the investment implications of the trend "{report.trend}" across
{len(report.mapped_companies)} publicly traded companies. Our analysis combines technical
indicators, fundamental metrics, social sentiment, and AI-powered research to identify
high-conviction investment opportunities.
        """.strip()

        doc.add_paragraph(summary_text)
        doc.add_paragraph()

        # Key metrics table
        doc.add_heading('Key Metrics at a Glance', level=2)

        buy_signals = sum(1 for c in report.mapped_companies if 'Buy' in c.signal.value)
        hold_signals = sum(1 for c in report.mapped_companies if c.signal.value == 'Hold')
        sell_signals = sum(1 for c in report.mapped_companies if 'Sell' in c.signal.value)

        avg_confidence = np.mean([c.confidence_score for c in report.mapped_companies]) if report.mapped_companies else 0

        table = doc.add_table(rows=4, cols=4)
        table.style = 'Light Grid Accent 1'

        # Headers
        headers = ['Metric', 'Value', 'Metric', 'Value']
        for i, header in enumerate(headers):
            cell = table.rows[0].cells[i]
            cell.text = header
            cell.paragraphs[0].runs[0].font.bold = True
            self._set_cell_background(cell, self.colors['primary'])
            cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)

        # Data
        metrics_data = [
            [("Companies Analyzed", str(len(report.mapped_companies))),
             ("Avg. Confidence", f"{avg_confidence:.0%}")],
            [("Buy Signals", f"{buy_signals} ({buy_signals/len(report.mapped_companies)*100:.0f}%)" if report.mapped_companies else "0"),
             ("Hold Signals", f"{hold_signals}")],
            [("Sell Signals", f"{sell_signals}"),
             ("Analysis Date", datetime.now().strftime("%Y-%m-%d"))]
        ]

        for row_idx, row_data in enumerate(metrics_data, 1):
            for col_pair_idx, (label, value) in enumerate(row_data):
                table.rows[row_idx].cells[col_pair_idx * 2].text = label
                table.rows[row_idx].cells[col_pair_idx * 2 + 1].text = value

        doc.add_paragraph()

        # Top opportunities
        doc.add_heading('Top Investment Opportunities', level=2)

        if report.mapped_companies:
            # Get top 3 by confidence and signal strength
            top_companies = sorted(report.mapped_companies,
                                   key=lambda c: c.confidence_score,
                                   reverse=True)[:3]

            for i, company in enumerate(top_companies, 1):
                p = doc.add_paragraph()
                run = p.add_run(f"{i}. {company.ticker} - {company.company_name}")
                run.bold = True
                run.font.size = Pt(12)

                # Signal color
                if 'Buy' in company.signal.value:
                    run.font.color.rgb = self.colors['positive']
                elif 'Sell' in company.signal.value:
                    run.font.color.rgb = self.colors['negative']
                else:
                    run.font.color.rgb = self.colors['neutral']

                details = doc.add_paragraph(style='List Bullet')
                details.add_run(f"Signal: {company.signal.value} | ")
                details.add_run(f"Confidence: {company.confidence_score:.0%} | ")
                details.add_run(f"Sector: {company.sector}")

                if company.technicals.current_price > 0:
                    price_details = doc.add_paragraph(style='List Bullet')
                    price_details.add_run(f"Price: ${company.technicals.current_price:.2f} | ")
                    price_details.add_run(f"1M Change: {company.technicals.price_change_1m:+.1f}% | ")
                    price_details.add_run(f"RSI: {company.technicals.rsi_14:.1f}")

        # Key findings
        doc.add_heading('Key Findings', level=2)

        for finding in report.key_findings[:5]:
            doc.add_paragraph(finding, style='List Bullet')

        # Investment implications
        doc.add_heading('Investment Implications', level=2)

        for impl in report.investment_implications[:5]:
            doc.add_paragraph(impl, style='List Bullet')

        doc.add_page_break()

    def _add_investment_thesis(self, doc, report):
        """Add investment thesis section"""
        doc.add_heading('Investment Thesis', level=1)

        doc.add_paragraph(
            f"""Our analysis of "{report.trend}" reveals significant investment opportunities
across {len(report.mapped_companies)} companies with varying exposure levels."""
        )

        doc.add_heading('Trend Impact Assessment', level=2)

        # Trend classification
        if report.mapped_companies:
            # Analyze which sectors are most impacted
            sector_counts = {}
            for company in report.mapped_companies:
                sector_counts[company.sector] = sector_counts.get(company.sector, 0) + 1

            top_sectors = sorted(sector_counts.items(), key=lambda x: x[1], reverse=True)[:3]

            doc.add_paragraph(
                f"The trend primarily affects companies in the {top_sectors[0][0]} sector, "
                f"with {top_sectors[0][1]} companies showing direct exposure."
            )

        # AI-generated insights (if available)
        if report.trend_research:
            doc.add_heading('AI Research Insights', level=2)
            for insight in report.trend_research[:2]:
                if insight.summary:
                    doc.add_paragraph(insight.summary)
                    doc.add_paragraph()

        doc.add_page_break()

    def _add_trend_overview(self, doc, report, charts):
        """Add trend overview section"""
        doc.add_heading('Trend Overview & Market Analysis', level=1)

        doc.add_heading('Trend Characteristics', level=2)

        # Trend metrics if available
        doc.add_paragraph(f"Trend: {report.trend}")
        doc.add_paragraph(f"Classification: {report.trend_classification}")
        doc.add_paragraph(f"Overall Sentiment: {report.overall_sentiment}")

        # Charts
        if 'trend_overview' in charts and os.path.exists(charts['trend_overview']):
            doc.add_heading('Market Impact Visualization', level=2)
            doc.add_picture(charts['trend_overview'], width=Inches(6))

        doc.add_page_break()

    def _add_company_deep_dives(self, doc, report, charts):
        """Add detailed company analysis"""
        doc.add_heading('Company Deep Dives', level=1)

        for i, company in enumerate(report.mapped_companies[:5], 1):
            doc.add_heading(f"{company.ticker} - {company.company_name}", level=2)

            # Company overview
            overview_table = doc.add_table(rows=3, cols=4)
            overview_table.style = 'Light List Accent 1'

            overview_data = [
                ("Sector", company.sector, "Industry", company.industry),
                ("Signal", company.signal.value, "Confidence", f"{company.confidence_score:.0%}"),
                ("Relevance", f"{company.trend_relevance:.0%}", "Risk Level", company.risk_assessment.overall_risk.value)
            ]

            for row_idx, row_data in enumerate(overview_data):
                for col_idx in range(0, 4, 2):
                    overview_table.rows[row_idx].cells[col_idx].text = row_data[col_idx]
                    overview_table.rows[row_idx].cells[col_idx + 1].text = row_data[col_idx + 1]
                    overview_table.rows[row_idx].cells[col_idx].paragraphs[0].runs[0].font.bold = True

            doc.add_paragraph()

            # Technical Analysis
            if company.technicals.current_price > 0:
                doc.add_heading('Technical Analysis', level=3)

                tech_table = doc.add_table(rows=5, cols=4)
                tech_table.style = 'Light Grid'

                tech_data = [
                    ("Metric", "Value", "Metric", "Value"),
                    ("Current Price", f"${company.technicals.current_price:.2f}",
                     "1M Change", f"{company.technicals.price_change_1m:+.1f}%"),
                    ("RSI (14)", f"{company.technicals.rsi_14:.1f}",
                     "MACD Signal", company.technicals.macd_signal_str),
                    ("Volatility", f"{company.technicals.volatility_20d:.1f}%",
                     "Volume Ratio", f"{company.technicals.volume_ratio:.2f}x"),
                    ("Tech Signal", company.technicals.overall_technical_signal,
                     "MA Signal", company.technicals.ma_signal)
                ]

                for row_idx, row_data in enumerate(tech_data):
                    for col_idx, cell_value in enumerate(row_data):
                        tech_table.rows[row_idx].cells[col_idx].text = cell_value
                        if row_idx == 0:
                            tech_table.rows[row_idx].cells[col_idx].paragraphs[0].runs[0].font.bold = True

                doc.add_paragraph()

            # Risk Assessment
            doc.add_heading('Risk Assessment', level=3)

            risk = company.risk_assessment
            risk_text = f"""
Overall Risk: {risk.overall_risk.value} (Score: {risk.risk_score:.0f}/100)

Key Risk Factors:
"""
            doc.add_paragraph(risk_text)

            for rf in risk.risk_factors[:3]:
                doc.add_paragraph(rf, style='List Bullet')

            doc.add_paragraph()

            # Investment thesis (if available)
            if company.investment_thesis:
                doc.add_heading('Investment Thesis', level=3)
                doc.add_paragraph(company.investment_thesis[:800])

            doc.add_page_break()

    def _add_valuation_analysis(self, doc, report, charts):
        """Add valuation and price target analysis"""
        doc.add_heading('Valuation Analysis & Price Targets', level=1)

        doc.add_paragraph(
            "Our valuation analysis incorporates scenario-based price targets "
            "considering multiple market conditions and risk factors."
        )

        doc.add_paragraph()

        if report.mapped_companies:
            # Valuation summary table
            table = doc.add_table(rows=len(report.mapped_companies[:5]) + 1, cols=6)
            table.style = 'Medium Grid 1 Accent 1'

            # Headers
            headers = ["Ticker", "Current Price", "Bull Target", "Base Target", "Bear Target", "Upside %"]
            for i, header in enumerate(headers):
                cell = table.rows[0].cells[i]
                cell.text = header
                cell.paragraphs[0].runs[0].font.bold = True

            # Data
            for i, company in enumerate(report.mapped_companies[:5], 1):
                tech = company.technicals
                risk = company.risk_assessment

                if tech.current_price > 0:
                    current = tech.current_price
                    bull = risk.bull_case_target or current * 1.25
                    base = risk.base_case_target or current * 1.10
                    bear = risk.bear_case_target or current * 0.85
                    upside = ((base - current) / current * 100)

                    row_data = [
                        company.ticker,
                        f"${current:.2f}",
                        f"${bull:.2f}",
                        f"${base:.2f}",
                        f"${bear:.2f}",
                        f"{upside:+.1f}%"
                    ]

                    for j, value in enumerate(row_data):
                        table.rows[i].cells[j].text = value

        doc.add_paragraph()

        # Valuation methodology
        doc.add_heading('Valuation Methodology', level=2)

        methodology = """
Our price targets are derived using a combination of:

• Scenario Analysis: Bull, base, and bear cases based on market conditions
• Technical Indicators: Support/resistance levels, momentum indicators
• Risk Adjustment: Volatility and beta-adjusted expectations
• Peer Comparison: Sector relative valuation metrics
        """

        doc.add_paragraph(methodology)

        doc.add_page_break()

    def _add_risk_analysis(self, doc, report, charts):
        """Add comprehensive risk analysis"""
        doc.add_heading('Risk Assessment & Scenario Analysis', level=1)

        doc.add_heading('Overall Risk Profile', level=2)

        if report.mapped_companies:
            # Risk distribution
            low_risk = sum(1 for c in report.mapped_companies if c.risk_assessment.overall_risk.value == "Low")
            mod_risk = sum(1 for c in report.mapped_companies if c.risk_assessment.overall_risk.value == "Moderate")
            high_risk = sum(1 for c in report.mapped_companies if c.risk_assessment.overall_risk.value in ["High", "Very High"])

            doc.add_paragraph(
                f"Risk Distribution: {low_risk} Low Risk, {mod_risk} Moderate Risk, {high_risk} High Risk"
            )

        # Risk matrix chart
        if 'risk_matrix' in charts and os.path.exists(charts['risk_matrix']):
            doc.add_heading('Risk-Return Matrix', level=2)
            doc.add_picture(charts['risk_matrix'], width=Inches(6))

        # Key risks
        doc.add_heading('Key Risk Factors', level=2)

        all_risks = []
        for company in report.mapped_companies[:5]:
            all_risks.extend(company.risk_assessment.risk_factors)

        # Get unique risks
        unique_risks = list(set(all_risks))[:5]

        for risk in unique_risks:
            doc.add_paragraph(risk, style='List Bullet')

        doc.add_page_break()

    def _add_recommendations(self, doc, report):
        """Add investment recommendations"""
        doc.add_heading('Investment Recommendations', level=1)

        # Overall market view
        buy_count = sum(1 for c in report.mapped_companies if 'Buy' in c.signal.value)
        total = len(report.mapped_companies)

        if buy_count > total * 0.6:
            outlook = "BULLISH"
            color = self.colors['positive']
        elif buy_count < total * 0.3:
            outlook = "BEARISH"
            color = self.colors['negative']
        else:
            outlook = "NEUTRAL"
            color = self.colors['neutral']

        p = doc.add_paragraph()
        p.add_run("Market Outlook: ").bold = True
        run = p.add_run(outlook)
        run.font.bold = True
        run.font.size = Pt(14)
        run.font.color.rgb = color

        doc.add_paragraph()

        # Top picks
        doc.add_heading('Top Picks - BUY', level=2)

        if report.top_picks:
            for ticker in report.top_picks:
                company = next((c for c in report.mapped_companies if c.ticker == ticker), None)
                if company:
                    p = doc.add_paragraph()
                    run = p.add_run(f"✓ {ticker} - {company.company_name}")
                    run.font.color.rgb = self.colors['positive']
                    run.font.bold = True
                    run.font.size = Pt(12)

                    rationale = doc.add_paragraph(style='List Bullet')
                    rationale.add_run(f"Signal: {company.signal.value}, Confidence: {company.confidence_score:.0%}")

                    if company.technicals.current_price > 0:
                        price_info = doc.add_paragraph(style='List Bullet')
                        price_info.add_run(
                            f"Entry: ${company.technicals.current_price:.2f}, "
                            f"Target: ${company.risk_assessment.base_case_target:.2f}"
                        )
        else:
            doc.add_paragraph("No strong buy recommendations at this time.")

        # Avoid list
        doc.add_heading('Stocks to Avoid - SELL', level=2)

        if report.avoid_list:
            for ticker in report.avoid_list:
                company = next((c for c in report.mapped_companies if c.ticker == ticker), None)
                if company:
                    p = doc.add_paragraph()
                    run = p.add_run(f"✗ {ticker} - {company.company_name}")
                    run.font.color.rgb = self.colors['negative']
                    run.font.bold = True
                    run.font.size = Pt(12)

                    rationale = doc.add_paragraph(style='List Bullet')
                    rationale.add_run(f"Signal: {company.signal.value}, Risk: {company.risk_assessment.overall_risk.value}")
        else:
            doc.add_paragraph("No strong sell recommendations at this time.")

        doc.add_page_break()

    def _add_appendix(self, doc, report):
        """Add appendix with methodology"""
        doc.add_heading('Appendix', level=1)

        doc.add_heading('Methodology', level=2)

        methodology = """
This report employs a multi-factor analysis framework combining:

1. Technical Analysis
   • Moving averages (SMA 20/50/200, EMA 12/26)
   • Momentum indicators (RSI, MACD)
   • Volatility measures (ATR, Beta, Standard Deviation)
   • Volume analysis

2. Sentiment Analysis
   • Social media sentiment (Reddit, StockTwits, Twitter)
   • News sentiment from financial sources
   • Community engagement metrics

3. AI-Powered Research
   • Perplexity Pro for real-time market research
   • Claude/GPT-4 for investment thesis generation
   • Multi-source validation

4. Risk Assessment
   • Multi-factor risk scoring
   • Scenario analysis (Bull/Base/Bear cases)
   • Volatility and liquidity risk
   • Fundamental risk factors

5. Trend Mapping
   • Product-to-company associations
   • Industry keyword analysis
   • Direct company mentions
   • Confidence-weighted scoring
        """

        doc.add_paragraph(methodology)

        doc.add_heading('Data Sources', level=2)

        sources = """
• Stock Data: Yahoo Finance (15-20 min delayed)
• Social Sentiment: Reddit (public API), StockTwits, Twitter
• Trends: Google Trends, News RSS feeds
• AI Research: Perplexity Pro API, Anthropic Claude API
• Technical Data: yfinance library
        """

        doc.add_paragraph(sources)

        doc.add_page_break()

    def _add_disclaimer(self, doc):
        """Add legal disclaimer"""
        doc.add_heading('Important Disclosures & Disclaimer', level=1)

        disclaimer = f"""
IMPORTANT LEGAL DISCLAIMER

This report is provided for informational and educational purposes only. It does not constitute:
• Investment advice or recommendations
• An offer to buy or sell securities
• Financial, legal, or tax advice
• A guarantee of future performance

Key Points:

1. Not Investment Advice: The information in this report should not be relied upon as the sole
   basis for investment decisions. Always consult with a qualified financial advisor.

2. No Guarantees: Past performance is not indicative of future results. All investments carry risk,
   including potential loss of principal.

3. AI-Generated Content: This report includes AI-generated analysis. While we strive for accuracy,
   AI systems can make mistakes. Always verify important information.

4. Data Limitations: Stock data may be delayed 15-20 minutes. Social sentiment is based on public
   sources and may not reflect institutional investor views.

5. No Relationship: We have no business relationship with any companies mentioned in this report
   and do not receive compensation from them.

6. Do Your Own Research: This report is a starting point. Conduct your own due diligence and
   consider your own financial situation, investment objectives, and risk tolerance.

7. Market Risks: Markets are volatile and unpredictable. Economic conditions, company performance,
   and other factors can change rapidly.

8. No Liability: The authors and publishers of this report accept no liability for any losses or
   damages arising from the use of this information.

By using this report, you acknowledge that you have read and understood these disclaimers.

Report Generated: {datetime.now().strftime("%B %d, %Y at %I:%M %p")}
Version: 3.0 Professional
© {datetime.now().year} Trend-to-Stock Analyzer Pro - All Rights Reserved

This is an automated report generated by AI-powered analysis tools.
        """

        p = doc.add_paragraph(disclaimer)
        for run in p.runs:
            run.font.size = Pt(9)
            run.font.color.rgb = self.colors['secondary']

    def _generate_professional_charts(self, report) -> Dict[str, str]:
        """Generate all professional charts"""
        charts = {}

        if not MATPLOTLIB_AVAILABLE or not report.mapped_companies:
            return charts

        # Chart 1: Trend Overview Dashboard
        charts['trend_overview'] = self._create_trend_dashboard(report)

        # Chart 2: Risk-Return Matrix
        charts['risk_matrix'] = self._create_risk_return_matrix(report)

        # Chart 3: Signal Distribution
        charts['signals'] = self._create_signal_distribution(report)

        return charts

    def _create_trend_dashboard(self, report) -> str:
        """Create comprehensive trend overview dashboard"""
        try:
            fig = plt.figure(figsize=(14, 8))
            gs = GridSpec(2, 3, figure=fig, hspace=0.3, wspace=0.3)

            # Chart 1: Signal Distribution (Pie)
            ax1 = fig.add_subplot(gs[0, 0])
            signals = [c.signal.value for c in report.mapped_companies]
            signal_counts = {}
            for s in signals:
                signal_counts[s] = signal_counts.get(s, 0) + 1

            colors_map = {
                'Strong Buy': '#228B22',
                'Buy': '#90EE90',
                'Hold': '#FFD700',
                'Sell': '#FFA500',
                'Strong Sell': '#DC143C'
            }

            chart_colors = [colors_map.get(s, '#808080') for s in signal_counts.keys()]

            ax1.pie(signal_counts.values(), labels=signal_counts.keys(),
                   autopct='%1.0f%%', colors=chart_colors, startangle=90)
            ax1.set_title('Signal Distribution', fontweight='bold', fontsize=12)

            # Chart 2: Confidence Scores (Bar)
            ax2 = fig.add_subplot(gs[0, 1:])
            tickers = [c.ticker for c in report.mapped_companies[:8]]
            confidences = [c.confidence_score * 100 for c in report.mapped_companies[:8]]

            bars = ax2.barh(tickers, confidences, color='steelblue')
            ax2.set_xlabel('Confidence Score (%)', fontweight='bold')
            ax2.set_title('Top Companies by Confidence', fontweight='bold', fontsize=12)
            ax2.set_xlim(0, 100)

            # Add value labels
            for i, (ticker, conf) in enumerate(zip(tickers, confidences)):
                ax2.text(conf + 2, i, f'{conf:.0f}%', va='center')

            # Chart 3: Risk Distribution (Bar)
            ax3 = fig.add_subplot(gs[1, 0])
            risk_levels = [c.risk_assessment.overall_risk.value for c in report.mapped_companies]
            risk_counts = {}
            for r in risk_levels:
                risk_counts[r] = risk_counts.get(r, 0) + 1

            risk_colors = {'Low': '#228B22', 'Moderate': '#FFD700', 'High': '#FF8C00', 'Very High': '#DC143C'}
            colors = [risk_colors.get(r, '#808080') for r in risk_counts.keys()]

            ax3.bar(risk_counts.keys(), risk_counts.values(), color=colors)
            ax3.set_ylabel('Number of Companies', fontweight='bold')
            ax3.set_title('Risk Distribution', fontweight='bold', fontsize=12)
            ax3.tick_params(axis='x', rotation=45)

            # Chart 4: Sector Distribution
            ax4 = fig.add_subplot(gs[1, 1:])
            sectors = [c.sector for c in report.mapped_companies]
            sector_counts = {}
            for s in sectors:
                sector_counts[s] = sector_counts.get(s, 0) + 1

            top_sectors = sorted(sector_counts.items(), key=lambda x: x[1], reverse=True)[:6]

            ax4.barh([s[0] for s in top_sectors], [s[1] for s in top_sectors], color='teal')
            ax4.set_xlabel('Number of Companies', fontweight='bold')
            ax4.set_title('Sector Exposure', fontweight='bold', fontsize=12)

            plt.suptitle(f'Trend Analysis Dashboard: {report.trend}',
                        fontsize=16, fontweight='bold', y=0.98)

            filepath = f"{self.charts_dir}/trend_dashboard.png"
            plt.savefig(filepath, dpi=150, bbox_inches='tight')
            plt.close()

            return filepath

        except Exception as e:
            self.logger.warning(f"Dashboard chart creation failed: {e}")
            return ""

    def _create_risk_return_matrix(self, report) -> str:
        """Create risk-return scatter plot"""
        try:
            fig, ax = plt.subplots(figsize=(10, 8))

            # Extract data
            risks = [c.risk_assessment.risk_score for c in report.mapped_companies if c.technicals.price_change_1m]
            returns = [c.technicals.price_change_1m for c in report.mapped_companies if c.technicals.price_change_1m]
            tickers = [c.ticker for c in report.mapped_companies if c.technicals.price_change_1m]

            # Color by signal
            colors = []
            for c in report.mapped_companies:
                if c.technicals.price_change_1m:
                    if 'Buy' in c.signal.value:
                        colors.append('#228B22')
                    elif 'Sell' in c.signal.value:
                        colors.append('#DC143C')
                    else:
                        colors.append('#FFD700')

            # Plot
            scatter = ax.scatter(risks, returns, c=colors, s=200, alpha=0.6, edgecolors='black', linewidth=1.5)

            # Labels
            for i, ticker in enumerate(tickers):
                ax.annotate(ticker, (risks[i], returns[i]), fontsize=9, ha='center', va='center', fontweight='bold')

            # Quadrant lines
            if risks and returns:
                ax.axhline(y=0, color='gray', linestyle='--', linewidth=1, alpha=0.5)
                ax.axvline(x=50, color='gray', linestyle='--', linewidth=1, alpha=0.5)

            ax.set_xlabel('Risk Score (0-100)', fontsize=12, fontweight='bold')
            ax.set_ylabel('1-Month Return (%)', fontsize=12, fontweight='bold')
            ax.set_title('Risk-Return Matrix', fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3)

            # Legend
            buy_patch = mpatches.Patch(color='#228B22', label='Buy Signal')
            hold_patch = mpatches.Patch(color='#FFD700', label='Hold Signal')
            sell_patch = mpatches.Patch(color='#DC143C', label='Sell Signal')
            ax.legend(handles=[buy_patch, hold_patch, sell_patch], loc='best')

            filepath = f"{self.charts_dir}/risk_return_matrix.png"
            plt.savefig(filepath, dpi=150, bbox_inches='tight')
            plt.close()

            return filepath

        except Exception as e:
            self.logger.warning(f"Risk-return matrix creation failed: {e}")
            return ""

    def _create_signal_distribution(self, report) -> str:
        """Create detailed signal distribution chart"""
        try:
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

            # Left: Signal counts
            signals = [c.signal.value for c in report.mapped_companies]
            signal_counts = {}
            for s in signals:
                signal_counts[s] = signal_counts.get(s, 0) + 1

            colors_map = {
                'Strong Buy': '#228B22',
                'Buy': '#90EE90',
                'Hold': '#FFD700',
                'Sell': '#FFA500',
                'Strong Sell': '#DC143C'
            }

            colors = [colors_map.get(s, '#808080') for s in signal_counts.keys()]

            ax1.bar(signal_counts.keys(), signal_counts.values(), color=colors, edgecolor='black', linewidth=1.5)
            ax1.set_ylabel('Number of Companies', fontweight='bold')
            ax1.set_title('Signal Distribution', fontweight='bold', fontsize=12)
            ax1.tick_params(axis='x', rotation=45)

            # Right: Confidence by signal
            signal_confidences = {}
            for c in report.mapped_companies:
                if c.signal.value not in signal_confidences:
                    signal_confidences[c.signal.value] = []
                signal_confidences[c.signal.value].append(c.confidence_score * 100)

            positions = list(range(len(signal_confidences)))
            labels = list(signal_confidences.keys())
            data = [signal_confidences[label] for label in labels]

            bp = ax2.boxplot(data, positions=positions, labels=labels, patch_artist=True)

            for patch, label in zip(bp['boxes'], labels):
                patch.set_facecolor(colors_map.get(label, '#808080'))
                patch.set_alpha(0.6)

            ax2.set_ylabel('Confidence Score (%)', fontweight='bold')
            ax2.set_title('Confidence Distribution by Signal', fontweight='bold', fontsize=12)
            ax2.tick_params(axis='x', rotation=45)
            ax2.set_ylim(0, 100)

            plt.tight_layout()

            filepath = f"{self.charts_dir}/signal_analysis.png"
            plt.savefig(filepath, dpi=150, bbox_inches='tight')
            plt.close()

            return filepath

        except Exception as e:
            self.logger.warning(f"Signal distribution chart creation failed: {e}")
            return ""

    def _set_cell_background(self, cell, color):
        """Set cell background color"""
        try:
            shading_elm = OxmlElement('w:shd')
            shading_elm.set(qn('w:fill'), self._rgb_to_hex(color))
            cell._element.get_or_add_tcPr().append(shading_elm)
        except:
            pass

    def _rgb_to_hex(self, rgb_color):
        """Convert RGBColor to hex"""
        return f"{rgb_color.r:02X}{rgb_color.g:02X}{rgb_color.b:02X}"


def main():
    """Test the report generator"""
    print("Professional IB Report Generator - Requires analysis data")


if __name__ == "__main__":
    main()
