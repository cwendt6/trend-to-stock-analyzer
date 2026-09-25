"""
Investment Banking Grade Report Generator
Produces professional equity research reports in Word format
"""

import os
from datetime import datetime
from typing import Optional
import logging

try:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    import matplotlib.pyplot as plt
    import numpy as np
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False


class IBReportGenerator:
    """Investment Banking quality report generator"""
    
    def __init__(self, output_dir: str = "reports"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(f"{output_dir}/charts", exist_ok=True)
        self.logger = logging.getLogger(__name__)
        
        self.colors = {
            'primary': RGBColor(0, 51, 102),
            'secondary': RGBColor(128, 128, 128),
            'positive': RGBColor(0, 128, 0),
            'negative': RGBColor(192, 0, 0),
        }
        
    def generate_report(self, report) -> Optional[str]:
        """Generate Word document from analysis report"""
        if not DOCX_AVAILABLE:
            return None
            
        doc = Document()
        charts = self._generate_charts(report)
        
        self._add_cover(doc, report)
        self._add_executive_summary(doc, report)
        self._add_company_analysis(doc, report, charts)
        self._add_recommendations(doc, report)
        self._add_disclaimer(doc)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_name = "".join(c if c.isalnum() else "_" for c in report.trend[:25])
        filename = f"{self.output_dir}/IB_Report_{safe_name}_{timestamp}.docx"
        
        doc.save(filename)
        return filename
        
    def _generate_charts(self, report) -> dict:
        """Generate analysis charts"""
        charts = {}
        if not MATPLOTLIB_AVAILABLE or not report.mapped_companies:
            return charts
            
        # Signal distribution chart
        try:
            fig, ax = plt.subplots(figsize=(8, 4))
            signals = [c.signal.value for c in report.mapped_companies]
            unique, counts = np.unique(signals, return_counts=True)
            colors = ['green' if 'Buy' in s else 'red' if 'Sell' in s else 'gray' for s in unique]
            ax.barh(unique, counts, color=colors)
            ax.set_xlabel('Number of Companies')
            ax.set_title('Signal Distribution')
            plt.tight_layout()
            path = f"{self.output_dir}/charts/signals.png"
            plt.savefig(path, dpi=150)
            plt.close()
            charts['signals'] = path
        except Exception as e:
            self.logger.warning(f"Chart error: {e}")
            
        # Confidence distribution
        try:
            fig, ax = plt.subplots(figsize=(8, 4))
            tickers = [c.ticker for c in report.mapped_companies[:10]]
            confidences = [c.confidence_score * 100 for c in report.mapped_companies[:10]]
            ax.barh(tickers, confidences, color='steelblue')
            ax.set_xlabel('Confidence (%)')
            ax.set_title('Company Confidence Scores')
            plt.tight_layout()
            path = f"{self.output_dir}/charts/confidence.png"
            plt.savefig(path, dpi=150)
            plt.close()
            charts['confidence'] = path
        except:
            pass
            
        return charts
        
    def _add_cover(self, doc, report):
        """Add cover page"""
        for _ in range(4):
            doc.add_paragraph()
            
        title = doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = title.add_run("EQUITY RESEARCH REPORT")
        run.font.size = Pt(14)
        run.font.color.rgb = self.colors['secondary']
        
        main = doc.add_paragraph()
        main.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = main.add_run(f"\n{report.trend.upper()}")
        run.font.size = Pt(28)
        run.font.bold = True
        run.font.color.rgb = self.colors['primary']
        
        sub = doc.add_paragraph()
        sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = sub.add_run("\nTrend-to-Stock Analysis")
        run.font.size = Pt(16)
        
        for _ in range(6):
            doc.add_paragraph()
            
        info = doc.add_paragraph()
        info.alignment = WD_ALIGN_PARAGRAPH.CENTER
        info.add_run(f"Report Date: {datetime.now().strftime('%B %d, %Y')}\n")
        info.add_run(f"Companies Analyzed: {len(report.mapped_companies)}\n")
        info.add_run(f"Analysis Type: Comprehensive Trend Analysis")
        
        doc.add_page_break()
        
    def _add_executive_summary(self, doc, report):
        """Add executive summary"""
        doc.add_heading('Executive Summary', level=1)
        
        # Key metrics table
        table = doc.add_table(rows=2, cols=4)
        table.style = 'Table Grid'
        
        headers = ['Companies', 'Buy Signals', 'Hold Signals', 'Sell Signals']
        buy = sum(1 for c in report.mapped_companies if 'Buy' in c.signal.value)
        hold = sum(1 for c in report.mapped_companies if c.signal.value == 'Hold')
        sell = sum(1 for c in report.mapped_companies if 'Sell' in c.signal.value)
        values = [str(len(report.mapped_companies)), str(buy), str(hold), str(sell)]
        
        for i, h in enumerate(headers):
            table.rows[0].cells[i].text = h
            run = table.rows[0].cells[i].paragraphs[0].runs[0]
            run.font.bold = True
            
        for i, v in enumerate(values):
            table.rows[1].cells[i].text = v
            
        doc.add_paragraph()
        
        # Summary
        if report.executive_summary:
            doc.add_paragraph(report.executive_summary)
        else:
            doc.add_paragraph(f"This analysis identified {len(report.mapped_companies)} "
                           f"companies with exposure to '{report.trend}'.")
            
        # Key findings
        doc.add_heading('Key Findings', level=2)
        for finding in report.key_findings[:5]:
            doc.add_paragraph(finding, style='List Bullet')
            
        # Implications
        doc.add_heading('Investment Implications', level=2)
        for impl in report.investment_implications[:5]:
            doc.add_paragraph(impl, style='List Bullet')
            
        doc.add_page_break()
        
    def _add_company_analysis(self, doc, report, charts):
        """Add company analysis section"""
        doc.add_heading('Company Analysis', level=1)
        
        # Summary table
        if report.mapped_companies:
            table = doc.add_table(rows=1, cols=5)
            table.style = 'Table Grid'
            
            for i, h in enumerate(['Ticker', 'Company', 'Signal', 'Confidence', 'Risk']):
                table.rows[0].cells[i].text = h
                table.rows[0].cells[i].paragraphs[0].runs[0].font.bold = True
                
            for company in report.mapped_companies[:10]:
                row = table.add_row()
                row.cells[0].text = company.ticker
                row.cells[1].text = company.company_name[:25]
                row.cells[2].text = company.signal.value
                row.cells[3].text = f"{company.confidence_score:.0%}"
                row.cells[4].text = company.risk_assessment.overall_risk.value
                
        doc.add_paragraph()
        
        # Charts
        if 'signals' in charts and os.path.exists(charts['signals']):
            doc.add_heading('Signal Distribution', level=2)
            doc.add_picture(charts['signals'], width=Inches(5.5))
            
        if 'confidence' in charts and os.path.exists(charts['confidence']):
            doc.add_heading('Confidence Analysis', level=2)
            doc.add_picture(charts['confidence'], width=Inches(5.5))
            
        doc.add_page_break()
        
        # Detailed analysis
        doc.add_heading('Detailed Company Analysis', level=1)
        
        for i, company in enumerate(report.mapped_companies[:5], 1):
            doc.add_heading(f'{company.ticker} - {company.company_name}', level=2)
            
            # Overview
            p = doc.add_paragraph()
            p.add_run(f"Sector: ").bold = True
            p.add_run(f"{company.sector} | ")
            p.add_run(f"Industry: ").bold = True
            p.add_run(company.industry)
            
            p = doc.add_paragraph()
            p.add_run(f"Signal: ").bold = True
            signal_run = p.add_run(company.signal.value)
            if 'Buy' in company.signal.value:
                signal_run.font.color.rgb = self.colors['positive']
            elif 'Sell' in company.signal.value:
                signal_run.font.color.rgb = self.colors['negative']
            p.add_run(f" | Confidence: {company.confidence_score:.0%}")
            
            # Technical metrics
            tech = company.technicals
            if tech.current_price > 0:
                doc.add_paragraph().add_run('Technical Analysis:').bold = True
                
                tech_table = doc.add_table(rows=3, cols=4)
                tech_table.style = 'Table Grid'
                
                tech_data = [
                    ['Price', f'${tech.current_price:.2f}', '1M Change', f'{tech.price_change_1m:+.1f}%'],
                    ['RSI(14)', f'{tech.rsi_14:.1f}', 'MACD', tech.macd_signal_str],
                    ['Volatility', f'{tech.volatility_20d:.1f}%', 'Signal', tech.overall_technical_signal],
                ]
                
                for row_idx, row_data in enumerate(tech_data):
                    for col_idx, val in enumerate(row_data):
                        tech_table.rows[row_idx].cells[col_idx].text = val
                        
            # Risk assessment
            risk = company.risk_assessment
            doc.add_paragraph().add_run('Risk Assessment:').bold = True
            p = doc.add_paragraph()
            p.add_run(f"Overall Risk: {risk.overall_risk.value} (Score: {risk.risk_score:.0f}/100)")
            
            if risk.risk_factors:
                doc.add_paragraph("Risk Factors:")
                for rf in risk.risk_factors[:3]:
                    doc.add_paragraph(rf, style='List Bullet')
                    
            # Investment thesis
            if company.investment_thesis:
                doc.add_paragraph().add_run('Investment Thesis:').bold = True
                doc.add_paragraph(company.investment_thesis[:500])
                
            doc.add_paragraph()
            
        doc.add_page_break()
        
    def _add_recommendations(self, doc, report):
        """Add recommendations section"""
        doc.add_heading('Investment Recommendations', level=1)
        
        # Top picks
        doc.add_heading('Top Picks', level=2)
        if report.top_picks:
            for ticker in report.top_picks:
                company = next((c for c in report.mapped_companies if c.ticker == ticker), None)
                if company:
                    p = doc.add_paragraph()
                    run = p.add_run(f"✓ {ticker}")
                    run.font.color.rgb = self.colors['positive']
                    run.font.bold = True
                    p.add_run(f" - {company.company_name}: {company.signal.value}")
        else:
            doc.add_paragraph("No strong buy recommendations at this time.")
            
        # Avoid list
        doc.add_heading('Stocks to Avoid', level=2)
        if report.avoid_list:
            for ticker in report.avoid_list:
                company = next((c for c in report.mapped_companies if c.ticker == ticker), None)
                if company:
                    p = doc.add_paragraph()
                    run = p.add_run(f"✗ {ticker}")
                    run.font.color.rgb = self.colors['negative']
                    run.font.bold = True
                    p.add_run(f" - {company.company_name}: {company.signal.value}")
        else:
            doc.add_paragraph("No strong sell recommendations at this time.")
            
        # Summary recommendations
        doc.add_heading('Summary', level=2)
        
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
            color = self.colors['secondary']
            
        p = doc.add_paragraph()
        p.add_run("Overall Outlook: ").bold = True
        run = p.add_run(outlook)
        run.font.color.rgb = color
        run.font.bold = True
        
        doc.add_page_break()
        
    def _add_disclaimer(self, doc):
        """Add disclaimer"""
        doc.add_heading('Disclaimer', level=1)
        
        disclaimer = """
IMPORTANT DISCLOSURES

This report is provided for informational purposes only and does not constitute investment advice, 
a recommendation to buy or sell securities, or an offer to buy or sell securities.

The information contained in this report is based on sources believed to be reliable, but no 
representation or warranty is made as to its accuracy or completeness. Past performance is not 
indicative of future results.

Investment in securities involves risks, including the potential loss of principal. Before making 
any investment decision, you should consult with a qualified financial advisor and consider your 
own financial situation, investment objectives, and risk tolerance.

The authors and publishers of this report are not registered investment advisors and do not 
provide personalized investment advice. Any opinions expressed herein are subject to change 
without notice.

This report may contain forward-looking statements that involve risks and uncertainties. Actual 
results may differ materially from those expressed or implied in such statements.

© {year} - All Rights Reserved
        """.format(year=datetime.now().year)
        
        p = doc.add_paragraph(disclaimer.strip())
        p.paragraph_format.space_after = Pt(12)
        
        for run in p.runs:
            run.font.size = Pt(9)
            run.font.color.rgb = self.colors['secondary']


def main():
    """Test the report generator"""
    print("IB Report Generator - requires analysis data from trend_analyzer_pro.py")
    

if __name__ == "__main__":
    main()
