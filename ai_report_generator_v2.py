"""
AI-Powered Report Generator for Trend-to-Stock Analysis
Uses Hugging Face models for summarization and creates Word documents
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import json
import logging
import os
from dataclasses import dataclass
import warnings
warnings.filterwarnings('ignore')

# Hugging Face imports
from transformers import pipeline, AutoTokenizer, AutoModelForSeq2SeqLM
import torch

# Document generation imports
try:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.style import WD_STYLE_TYPE
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    print("⚠️ python-docx not installed. Install with: pip install python-docx")

# Matplotlib for charts
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.figure import Figure
import seaborn as sns
sns.set_style("whitegrid")

@dataclass
class TrendSummary:
    trend: str
    companies: List[Dict]
    sentiment: str
    growth_rate: float
    confidence: float
    key_insights: List[str]
    ai_summary: str = ""

class AIReportGenerator:
    def __init__(self, db_path: str = "free_trend_mapping.db"):
        self.db_path = db_path
        self.setup_logging()
        self.setup_ai_models()
        
    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('ai_report_generator.log', mode='a'),
                logging.StreamHandler()
            ]
        )
        
    def setup_ai_models(self):
        """Initialize Hugging Face models for summarization"""
        try:
            # Check for CUDA availability
            self.device = 0 if torch.cuda.is_available() else -1
            
            # Initialize summarization pipeline with BART model (open-source)
            logging.info("Loading Hugging Face summarization model...")
            self.summarizer = pipeline(
                "summarization",
                model="facebook/bart-large-cnn",
                device=self.device,
                max_length=150,
                min_length=30,
                do_sample=False
            )
            
            # Alternative: Use T5 for more flexible generation
            self.text_generator = pipeline(
                "text2text-generation",
                model="google/flan-t5-base",
                device=self.device,
                max_length=200
            )
            
            logging.info("✅ AI models loaded successfully")
            
        except Exception as e:
            logging.warning(f"Could not load full AI models: {e}")
            logging.info("Using fallback summarization method")
            self.summarizer = None
            self.text_generator = None
    
    def fetch_trend_data(self, days: int = 7) -> pd.DataFrame:
        """Fetch trend analysis data from database"""
        conn = sqlite3.connect(self.db_path)
        
        query = """
        SELECT 
            th.trend,
            th.ticker,
            th.confidence,
            th.date_mapped,
            th.stock_price,
            th.volume,
            th.search_volume,
            th.sentiment_score,
            c.company_name,
            c.sector,
            c.market_cap
        FROM trend_history th
        JOIN companies c ON th.ticker = c.ticker
        WHERE th.date_mapped >= datetime('now', '-{} days')
        ORDER BY th.date_mapped DESC, th.confidence DESC
        """.format(days)
        
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        return df
    
    def ai_summarize_text(self, text: str, prompt_type: str = "summary") -> str:
        """Generate AI summary using Hugging Face models"""
        if not text or len(text.strip()) < 50:
            return text
        
        try:
            if prompt_type == "summary" and self.summarizer:
                # Use BART for straightforward summarization
                summary = self.summarizer(text, max_length=130, min_length=30)
                return summary[0]['summary_text']
                
            elif prompt_type == "insights" and self.text_generator:
                # Use T5 for generating insights
                prompt = f"Generate key insights from this financial data: {text[:1000]}"
                result = self.text_generator(prompt, max_length=150)
                return result[0]['generated_text']
                
            elif prompt_type == "recommendations" and self.text_generator:
                # Use T5 for generating recommendations
                prompt = f"Based on this trend analysis, provide investment recommendations: {text[:800]}"
                result = self.text_generator(prompt, max_length=200)
                return result[0]['generated_text']
                
        except Exception as e:
            logging.warning(f"AI summarization failed: {e}")
        
        # Fallback to rule-based summarization
        return self.fallback_summarize(text)
    
    def fallback_summarize(self, text: str) -> str:
        """Fallback summarization without AI models"""
        sentences = text.split('. ')
        if len(sentences) <= 3:
            return text
        
        # Simple extractive summarization - take first and most important sentences
        important_keywords = ['surge', 'growth', 'increase', 'decline', 'trend', 'performance', 'momentum']
        
        scored_sentences = []
        for sentence in sentences:
            score = sum(1 for keyword in important_keywords if keyword in sentence.lower())
            scored_sentences.append((score, sentence))
        
        scored_sentences.sort(key=lambda x: x[0], reverse=True)
        
        # Take top 3 sentences
        summary_sentences = [sentences[0]]  # Always include first sentence
        summary_sentences.extend([s[1] for s in scored_sentences[:2]])
        
        return '. '.join(summary_sentences) + '.'
    
    def analyze_trends(self, df: pd.DataFrame) -> List[TrendSummary]:
        """Analyze trends and generate summaries"""
        trend_summaries = []
        
        # Group by trend
        grouped = df.groupby('trend')
        
        for trend_name, group in grouped:
            # Get top companies for this trend
            top_companies = group.nlargest(5, 'confidence')[
                ['ticker', 'company_name', 'confidence', 'sector', 'sentiment_score']
            ].to_dict('records')
            
            # Calculate metrics
            avg_sentiment = group['sentiment_score'].mean()
            avg_confidence = group['confidence'].mean()
            search_volume = group['search_volume'].max()
            
            # Determine sentiment label
            if avg_sentiment > 0.3:
                sentiment = "Positive"
            elif avg_sentiment < -0.3:
                sentiment = "Negative"
            else:
                sentiment = "Neutral"
            
            # Generate insights
            insights = self.generate_insights(trend_name, group, top_companies)
            
            # Create detailed text for AI summarization
            detailed_text = self.create_detailed_text(trend_name, group, top_companies, insights)
            
            # Generate AI summary
            ai_summary = self.ai_summarize_text(detailed_text, "summary")
            
            trend_summaries.append(TrendSummary(
                trend=trend_name,
                companies=top_companies,
                sentiment=sentiment,
                growth_rate=0.0,  # Calculate if you have historical data
                confidence=avg_confidence,
                key_insights=insights,
                ai_summary=ai_summary
            ))
        
        # Sort by confidence
        trend_summaries.sort(key=lambda x: x.confidence, reverse=True)
        
        return trend_summaries
    
    def generate_insights(self, trend: str, data: pd.DataFrame, top_companies: List[Dict]) -> List[str]:
        """Generate analytical insights from trend data"""
        insights = []
        
        # Sentiment insight
        avg_sentiment = data['sentiment_score'].mean()
        if avg_sentiment > 0.5:
            insights.append(f"Strong positive market sentiment ({avg_sentiment:.2f}) indicates bullish outlook")
        elif avg_sentiment < -0.5:
            insights.append(f"Negative sentiment ({avg_sentiment:.2f}) suggests caution is warranted")
        
        # Volume insight
        max_volume = data['volume'].max()
        avg_volume = data['volume'].mean()
        if max_volume > avg_volume * 2:
            insights.append(f"Trading volume spike detected (2x average), indicating high market interest")
        
        # Sector concentration
        sector_counts = data['sector'].value_counts()
        if len(sector_counts) > 0:
            top_sector = sector_counts.index[0]
            sector_pct = (sector_counts.iloc[0] / len(data)) * 100
            insights.append(f"{sector_pct:.0f}% of matches in {top_sector} sector")
        
        # Confidence insight
        high_confidence = data[data['confidence'] > 0.8]
        if len(high_confidence) > 0:
            insights.append(f"{len(high_confidence)} companies with high confidence matches (>0.8)")
        
        # Market cap insight
        avg_market_cap = data['market_cap'].mean()
        if avg_market_cap > 500000:  # $500B
            insights.append("Trend primarily affects mega-cap companies")
        elif avg_market_cap > 100000:  # $100B
            insights.append("Trend impacts large-cap companies")
        
        return insights
    
    def create_detailed_text(self, trend: str, data: pd.DataFrame, top_companies: List[Dict], insights: List[str]) -> str:
        """Create detailed text for AI summarization"""
        text = f"Trend Analysis for '{trend}': "
        
        text += f"This trend has been mapped to {len(data)} companies with an average confidence of {data['confidence'].mean():.2f}. "
        
        text += f"The top matched companies are: "
        for company in top_companies[:3]:
            text += f"{company['ticker']} ({company['company_name']}) with {company['confidence']:.2f} confidence, "
        
        text += f"The overall market sentiment is {data['sentiment_score'].mean():.2f}. "
        
        text += "Key insights include: " + " ".join(insights)
        
        text += f" Search volume reached {data['search_volume'].max():,}. "
        
        text += f"The trend spans across {data['sector'].nunique()} different sectors, "
        text += f"with {data['sector'].value_counts().index[0]} being the most represented. "
        
        return text
    
    def create_visualizations(self, df: pd.DataFrame) -> Dict[str, str]:
        """Create charts and save them"""
        viz_files = {}
        
        try:
            # 1. Top Trends by Confidence
            plt.figure(figsize=(12, 6))
            trend_confidence = df.groupby('trend')['confidence'].mean().nlargest(10)
            trend_confidence.plot(kind='barh', color='steelblue')
            plt.title('Top 10 Trends by Average Confidence Score', fontsize=14, fontweight='bold')
            plt.xlabel('Average Confidence Score')
            plt.tight_layout()
            plt.savefig('trend_confidence.png', dpi=100, bbox_inches='tight')
            viz_files['confidence'] = 'trend_confidence.png'
            plt.close()
            
            # 2. Sentiment Distribution
            plt.figure(figsize=(10, 6))
            sentiment_by_trend = df.groupby('trend')['sentiment_score'].mean().nlargest(15)
            colors = ['green' if x > 0 else 'red' for x in sentiment_by_trend.values]
            sentiment_by_trend.plot(kind='barh', color=colors)
            plt.title('Trend Sentiment Analysis', fontsize=14, fontweight='bold')
            plt.xlabel('Average Sentiment Score')
            plt.axvline(x=0, color='black', linestyle='-', linewidth=0.5)
            plt.tight_layout()
            plt.savefig('trend_sentiment.png', dpi=100, bbox_inches='tight')
            viz_files['sentiment'] = 'trend_sentiment.png'
            plt.close()
            
            # 3. Sector Distribution
            plt.figure(figsize=(10, 8))
            sector_counts = df['sector'].value_counts().head(10)
            plt.pie(sector_counts.values, labels=sector_counts.index, autopct='%1.1f%%', startangle=90)
            plt.title('Top 10 Sectors in Trend Analysis', fontsize=14, fontweight='bold')
            plt.tight_layout()
            plt.savefig('sector_distribution.png', dpi=100, bbox_inches='tight')
            viz_files['sectors'] = 'sector_distribution.png'
            plt.close()
            
            # 4. Time Series of Trend Discovery
            if 'date_mapped' in df.columns:
                plt.figure(figsize=(14, 6))
                df['date_mapped'] = pd.to_datetime(df['date_mapped'])
                daily_trends = df.groupby(df['date_mapped'].dt.date).size()
                daily_trends.plot(kind='line', marker='o', color='darkblue', linewidth=2)
                plt.title('Trend Discovery Timeline', fontsize=14, fontweight='bold')
                plt.xlabel('Date')
                plt.ylabel('Number of Trend Mappings')
                plt.grid(True, alpha=0.3)
                plt.xticks(rotation=45)
                plt.tight_layout()
                plt.savefig('trend_timeline.png', dpi=100, bbox_inches='tight')
                viz_files['timeline'] = 'trend_timeline.png'
                plt.close()
            
        except Exception as e:
            logging.warning(f"Visualization creation failed: {e}")
        
        return viz_files
    
    def generate_executive_summary(self, trend_summaries: List[TrendSummary], df: pd.DataFrame) -> str:
        """Generate AI-powered executive summary"""
        # Create comprehensive text for summarization
        exec_text = f"""
        Analysis Period: Last 7 days
        Total Trends Analyzed: {len(trend_summaries)}
        Total Company Mappings: {len(df)}
        Average Confidence Score: {df['confidence'].mean():.2f}
        
        Top Performing Trends:
        """
        
        for summary in trend_summaries[:5]:
            exec_text += f"\n- {summary.trend}: {len(summary.companies)} companies, "
            exec_text += f"{summary.sentiment} sentiment, {summary.confidence:.2f} confidence"
        
        exec_text += f"""
        
        Market Sentiment Overview:
        - Positive Trends: {sum(1 for s in trend_summaries if s.sentiment == 'Positive')}
        - Neutral Trends: {sum(1 for s in trend_summaries if s.sentiment == 'Neutral')}
        - Negative Trends: {sum(1 for s in trend_summaries if s.sentiment == 'Negative')}
        
        Key Sectors Impacted: {', '.join(df['sector'].value_counts().head(5).index.tolist())}
        
        Investment Implications: The analysis reveals significant market movements in technology and consumer sectors,
        with particular strength in companies exposed to AI, electric vehicles, and digital transformation trends.
        Risk management should focus on sectors showing negative sentiment while capitalizing on high-confidence
        positive trends.
        """
        
        # Generate AI summary
        if self.text_generator:
            prompt = f"Provide executive summary and investment recommendations based on: {exec_text[:1500]}"
            try:
                result = self.text_generator(prompt, max_length=300)
                return result[0]['generated_text']
            except:
                pass
        
        # Use standard summarization
        return self.ai_summarize_text(exec_text, "summary")
    
    def create_word_document(self, trend_summaries: List[TrendSummary], df: pd.DataFrame, viz_files: Dict[str, str]) -> str:
        """Create a Word document with the report"""
        if not DOCX_AVAILABLE:
            logging.warning("python-docx not available, skipping Word document creation")
            return None
        
        doc = Document()
        
        # Add title
        title = doc.add_heading('AI-Powered Trend Analysis Report', 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Add metadata
        doc.add_paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        doc.add_paragraph(f"Analysis Period: Last 7 days")
        doc.add_paragraph(f"Powered by Hugging Face AI Models")
        
        # Add executive summary
        doc.add_heading('Executive Summary', level=1)
        exec_summary = self.generate_executive_summary(trend_summaries, df)
        doc.add_paragraph(exec_summary)
        
        # Add key metrics
        doc.add_heading('Key Metrics', level=1)
        metrics_text = f"""
        • Total Trends Analyzed: {len(trend_summaries)}
        • Total Company Mappings: {len(df)}
        • Average Confidence Score: {df['confidence'].mean():.3f}
        • Average Sentiment: {df['sentiment_score'].mean():.3f}
        • Top Sector: {df['sector'].value_counts().index[0] if len(df) > 0 else 'N/A'}
        """
        doc.add_paragraph(metrics_text)
        
        # Add visualizations
        if viz_files:
            doc.add_heading('Visual Analysis', level=1)
            for viz_type, filepath in viz_files.items():
                if os.path.exists(filepath):
                    doc.add_picture(filepath, width=Inches(6))
                    doc.add_paragraph(f"Figure: {viz_type.replace('_', ' ').title()}")
        
        # Add top trends with AI summaries
        doc.add_heading('Top Trending Topics - AI Analysis', level=1)
        
        for i, summary in enumerate(trend_summaries[:10], 1):
            doc.add_heading(f"{i}. {summary.trend}", level=2)
            
            # Add AI summary
            if summary.ai_summary:
                ai_para = doc.add_paragraph()
                ai_para.add_run("AI Summary: ").bold = True
                ai_para.add_run(summary.ai_summary)
            
            # Add metrics
            doc.add_paragraph(f"Sentiment: {summary.sentiment} | Confidence: {summary.confidence:.3f}")
            
            # Add top companies
            doc.add_paragraph("Top Company Matches:")
            for company in summary.companies[:3]:
                doc.add_paragraph(
                    f"  • {company['ticker']} - {company['company_name']} "
                    f"(Confidence: {company['confidence']:.3f}, Sector: {company['sector']})",
                    style='List Bullet'
                )
            
            # Add insights
            if summary.key_insights:
                doc.add_paragraph("Key Insights:")
                for insight in summary.key_insights[:3]:
                    doc.add_paragraph(f"  • {insight}", style='List Bullet')
        
        # Add recommendations section
        doc.add_heading('AI-Generated Investment Recommendations', level=1)
        
        # Generate recommendations using AI
        recommendations_text = self.generate_ai_recommendations(trend_summaries, df)
        doc.add_paragraph(recommendations_text)
        
        # Add disclaimer
        doc.add_page_break()
        doc.add_heading('Disclaimer', level=1)
        disclaimer = """
        This report is generated using AI models and automated analysis. It is provided for informational 
        purposes only and should not be considered as financial advice. Always conduct your own research 
        and consult with qualified financial advisors before making investment decisions.
        
        AI models used: Hugging Face BART-large-CNN for summarization, Google Flan-T5 for text generation.
        """
        doc.add_paragraph(disclaimer)
        
        # Save document
        filename = f"ai_trend_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
        doc.save(filename)
        logging.info(f"✅ Word document saved: {filename}")
        
        return filename
    
    def generate_ai_recommendations(self, trend_summaries: List[TrendSummary], df: pd.DataFrame) -> str:
        """Generate AI-powered investment recommendations"""
        # Prepare context for AI
        positive_trends = [s for s in trend_summaries if s.sentiment == "Positive"]
        high_confidence = [s for s in trend_summaries if s.confidence > 0.7]
        
        context = f"""
        Based on analysis of {len(trend_summaries)} trends:
        - {len(positive_trends)} show positive sentiment
        - {len(high_confidence)} have high confidence scores
        - Top sectors: {', '.join(df['sector'].value_counts().head(3).index.tolist())}
        - Average market sentiment: {df['sentiment_score'].mean():.2f}
        """
        
        if self.text_generator:
            prompt = f"Generate specific investment recommendations based on this trend analysis: {context}"
            try:
                result = self.text_generator(prompt, max_length=250)
                return result[0]['generated_text']
            except:
                pass
        
        # Fallback recommendations
        recommendations = []
        
        if positive_trends:
            top_positive = positive_trends[0]
            recommendations.append(
                f"Consider exposure to {top_positive.trend} through "
                f"{top_positive.companies[0]['ticker'] if top_positive.companies else 'related ETFs'}"
            )
        
        if df['sector'].value_counts().index[0] == 'Technology':
            recommendations.append("Technology sector shows strong momentum - consider tech-focused positions")
        
        volatile_sectors = df.groupby('sector')['sentiment_score'].std().nlargest(3).index.tolist()
        if volatile_sectors:
            recommendations.append(f"Monitor volatility in {', '.join(volatile_sectors[:2])} sectors")
        
        return "\n".join(recommendations)
    
    def generate_full_report(self, days: int = 7) -> Optional[str]:
        """Main method to generate complete AI-powered report"""
        try:
            logging.info("Starting AI-powered report generation...")
            
            # Fetch data
            df = self.fetch_trend_data(days)
            
            if df.empty:
                logging.warning("No trend data found for report generation")
                return None
            
            logging.info(f"Fetched {len(df)} trend records")
            
            # Analyze trends
            trend_summaries = self.analyze_trends(df)
            logging.info(f"Analyzed {len(trend_summaries)} unique trends")
            
            # Create visualizations
            viz_files = self.create_visualizations(df)
            logging.info(f"Created {len(viz_files)} visualizations")
            
            # Generate Word document
            doc_filename = self.create_word_document(trend_summaries, df, viz_files)
            
            # Print summary to console
            print("\n" + "="*70)
            print("🤖 AI-POWERED REPORT GENERATION COMPLETE")
            print("="*70)
            print(f"📊 Trends Analyzed: {len(trend_summaries)}")
            print(f"🏢 Companies Mapped: {len(df)}")
            print(f"📈 Average Confidence: {df['confidence'].mean():.3f}")
            print(f"😊 Average Sentiment: {df['sentiment_score'].mean():.3f}")
            
            print("\n🔝 TOP 3 TRENDS BY CONFIDENCE:")
            for i, summary in enumerate(trend_summaries[:3], 1):
                print(f"\n{i}. {summary.trend}")
                print(f"   📊 Confidence: {summary.confidence:.3f}")
                print(f"   😊 Sentiment: {summary.sentiment}")
                if summary.companies:
                    print(f"   🏢 Top Match: {summary.companies[0]['ticker']} - {summary.companies[0]['company_name']}")
                if summary.ai_summary:
                    print(f"   🤖 AI Summary: {summary.ai_summary[:150]}...")
            
            print("\n📁 FILES GENERATED:")
            if doc_filename:
                print(f"   📄 Word Document: {doc_filename}")
            for viz_type, filepath in viz_files.items():
                print(f"   📊 Visualization: {filepath}")
            
            print("\n✅ Report generation completed successfully!")
            print("="*70)
            
            return doc_filename
            
        except Exception as e:
            logging.error(f"Report generation failed: {e}")
            print(f"❌ Report generation failed: {e}")
            return None

# Standalone execution
if __name__ == "__main__":
    print("\n" + "="*70)
    print("🤖 AI-POWERED TREND ANALYSIS REPORT GENERATOR")
    print("="*70)
    print("📊 Using Hugging Face open-source models for AI summarization")
    print("📄 Generating Microsoft Word documents with visualizations")
    print("="*70)
    
    # Check for required packages
    required_packages = {
        'transformers': 'pip install transformers',
        'torch': 'pip install torch',
        'pandas': 'pip install pandas',
        'matplotlib': 'pip install matplotlib',
        'seaborn': 'pip install seaborn',
        'python-docx': 'pip install python-docx'
    }
    
    missing_packages = []
    for package, install_cmd in required_packages.items():
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append((package, install_cmd))
    
    if missing_packages:
        print("\n⚠️ Missing required packages:")
        for package, cmd in missing_packages:
            print(f"   • {package}: {cmd}")
        print("\nInstall all with: pip install transformers torch pandas matplotlib seaborn python-docx")
    
    # Initialize generator
    generator = AIReportGenerator()
    
    # Generate report
    print("\n📊 Generating AI-powered report...")
    report_file = generator.generate_full_report(days=7)
    
    if report_file:
        print(f"\n✅ Success! Report saved as: {report_file}")
    else:
        print("\n⚠️ Report generation completed with warnings. Check logs for details.")
