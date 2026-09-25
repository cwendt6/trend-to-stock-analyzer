#!/usr/bin/env python3
"""
Automatic Trend Discovery & Analysis Workflow
Discovers trending topics automatically and generates professional IB reports

Usage:
    python auto_analyzer.py                    # Discover trends and analyze automatically
    python auto_analyzer.py --max-trends 10    # Analyze top 10 trends
    python auto_analyzer.py --deep-research    # Enable AI research (requires API keys)
"""

import sys
import os
import logging
from datetime import datetime
from typing import List

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

from trend_discovery import TrendDiscovery
from trend_analyzer_pro import TrendAnalyzerPro, Config
from ib_report_pro import IBReportPro


class AutoTrendAnalyzer:
    """Automatic trend discovery and analysis"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.setup_logging()

        # Initialize components
        self.discovery = TrendDiscovery()
        self.analyzer = TrendAnalyzerPro()
        self.report_generator = IBReportPro()

    def setup_logging(self):
        """Configure logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('logs/auto_analyzer.log'),
                logging.StreamHandler()
            ]
        )

    def run_auto_analysis(self, max_trends: int = 5, deep_research: bool = False):
        """
        Main workflow: Discover trends → Analyze → Generate reports

        Args:
            max_trends: Number of top trends to analyze
            deep_research: Whether to use AI APIs for research
        """
        print("\n" + "="*80)
        print("🤖 AUTOMATIC TREND DISCOVERY & ANALYSIS")
        print("="*80)
        print()

        # Step 1: Discover Trends
        print("📡 Step 1: Discovering Trending Topics...")
        print("-" * 80)

        trends = self.discovery.discover_trends(max_trends=max_trends * 2)  # Get more, filter later

        if not trends:
            print("❌ No trends discovered. Check your internet connection and try again.")
            return

        self.discovery.print_trends(trends)

        # Filter to investable trends (those with clear company mappings)
        print("\n🔍 Filtering for investable trends...")
        investable_trends = self._filter_investable_trends(trends, max_trends)

        if not investable_trends:
            print("⚠️  No clearly investable trends found. Try again later.")
            return

        print(f"✅ Found {len(investable_trends)} investable trends")
        print()

        # Step 2: Analyze Each Trend
        print("="*80)
        print("📊 Step 2: Analyzing Trends & Mapping to Companies...")
        print("="*80)
        print()

        reports = []

        for i, trend in enumerate(investable_trends, 1):
            print(f"\n[{i}/{len(investable_trends)}] Analyzing: {trend.topic}")
            print("-" * 60)

            try:
                report = self.analyzer.analyze_trend(
                    trend.topic,
                    deep_research=deep_research
                )

                if report and report.mapped_companies:
                    reports.append(report)
                    print(f"✅ Mapped to {len(report.mapped_companies)} companies")

                    # Print quick summary
                    if report.mapped_companies:
                        top = report.mapped_companies[0]
                        print(f"   Top Match: {top.ticker} ({top.company_name})")
                        print(f"   Signal: {top.signal.value}, Confidence: {top.confidence_score:.0%}")
                else:
                    print("⚠️  No company mappings found")

            except Exception as e:
                print(f"❌ Analysis failed: {e}")
                self.logger.error(f"Analysis error for {trend.topic}: {e}")
                continue

        if not reports:
            print("\n❌ No successful analyses. No reports to generate.")
            return

        # Step 3: Generate Professional Reports
        print("\n" + "="*80)
        print("📄 Step 3: Generating Professional IB Reports...")
        print("="*80)
        print()

        generated_reports = []

        for i, report in enumerate(reports, 1):
            print(f"[{i}/{len(reports)}] Generating report for: {report.trend}")

            try:
                filepath = self.report_generator.generate_report(report)

                if filepath:
                    generated_reports.append(filepath)
                    print(f"✅ Report saved: {filepath}")
                else:
                    print("⚠️  Report generation failed")

            except Exception as e:
                print(f"❌ Report generation error: {e}")
                self.logger.error(f"Report error for {report.trend}: {e}")
                continue

        # Step 4: Summary
        print("\n" + "="*80)
        print("🎉 ANALYSIS COMPLETE!")
        print("="*80)
        print()

        print(f"📊 Trends Discovered: {len(trends)}")
        print(f"📈 Trends Analyzed: {len(reports)}")
        print(f"📄 Reports Generated: {len(generated_reports)}")
        print()

        if generated_reports:
            print("📁 Generated Reports:")
            for filepath in generated_reports:
                print(f"   • {os.path.basename(filepath)}")
            print()

        # Summary statistics
        self._print_summary_statistics(reports)

        print("="*80)

        return reports, generated_reports

    def _filter_investable_trends(self, trends: List, max_trends: int) -> List:
        """Filter trends to those most likely to have clear company mappings"""

        # Quick test each trend to see if it maps to companies
        investable = []

        for trend in trends:
            # Quick check: Does this trend have obvious company keywords?
            trend_lower = trend.topic.lower()

            # Skip generic news
            skip_words = ['dead', 'died', 'death', 'killed', 'murder', 'war',
                         'accident', 'crash', 'disaster', 'weather', 'storm',
                         'election', 'politics', 'government', 'president',
                         'celebrity', 'actor', 'singer', 'sports']

            if any(word in trend_lower for word in skip_words):
                continue

            # Prefer business/tech/finance topics
            prefer_words = ['stock', 'company', 'tech', 'ai', 'chip', 'electric',
                           'vehicle', 'sales', 'earnings', 'ipo', 'merger',
                           'acquisition', 'market', 'revenue', 'product', 'launch']

            is_preferred = any(word in trend_lower for word in prefer_words)

            # Try quick mapping
            try:
                # Get company mappings without full analysis
                test_mappings = self.analyzer._find_relevant_companies(trend.topic)

                if test_mappings and len(test_mappings) > 0:
                    # Boost score if preferred topic
                    if is_preferred:
                        trend.score += 0.2

                    investable.append(trend)

                    if len(investable) >= max_trends:
                        break

            except:
                continue

        return investable[:max_trends]

    def _print_summary_statistics(self, reports: List):
        """Print summary statistics across all reports"""
        if not reports:
            return

        print("📈 Summary Statistics:")
        print("-" * 40)

        # Aggregate metrics
        total_companies = sum(len(r.mapped_companies) for r in reports)
        all_companies = [c for r in reports for c in r.mapped_companies]

        if all_companies:
            # Signal distribution
            buy_count = sum(1 for c in all_companies if 'Buy' in c.signal.value)
            hold_count = sum(1 for c in all_companies if c.signal.value == 'Hold')
            sell_count = sum(1 for c in all_companies if 'Sell' in c.signal.value)

            print(f"   Total Companies Analyzed: {total_companies}")
            print(f"   Buy Signals: {buy_count} ({buy_count/total_companies*100:.0f}%)")
            print(f"   Hold Signals: {hold_count} ({hold_count/total_companies*100:.0f}%)")
            print(f"   Sell Signals: {sell_count} ({sell_count/total_companies*100:.0f}%)")

            # Sector distribution
            sectors = {}
            for c in all_companies:
                sectors[c.sector] = sectors.get(c.sector, 0) + 1

            top_sectors = sorted(sectors.items(), key=lambda x: x[1], reverse=True)[:3]

            print()
            print("   Top Sectors:")
            for sector, count in top_sectors:
                print(f"      • {sector}: {count} companies")

        print()


def print_banner():
    """Print welcome banner"""
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                   AUTOMATIC TREND ANALYZER v3.0                              ║
║              Discover → Analyze → Report (Fully Automated)                   ║
║                                                                              ║
║  Discovers trending topics and generates IB-grade investment reports         ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """)


def print_service_status():
    """Display which services are available"""
    services = Config.validate()

    print("🔌 Service Status:")
    print("-" * 50)

    service_info = {
        "perplexity": ("Perplexity Pro", "Real-time research"),
        "openai": ("OpenAI GPT-4", "AI analysis"),
        "anthropic": ("Anthropic Claude", "Financial reasoning"),
        "twitter": ("Twitter/X API", "Social sentiment")
    }

    for service, available in services.items():
        status = "✅ Ready" if available else "⚠️  Not configured"
        name, desc = service_info.get(service, (service, ""))
        print(f"  {status:20} {name:20} {desc}")

    print()

    has_ai = services.get("perplexity") or services.get("openai") or services.get("anthropic")

    if not has_ai:
        print("💡 TIP: Add API keys to .env for AI-powered research")
        print("   The system will work without them, but with limited insights.")
        print()


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Automatic Trend Discovery & Analysis')
    parser.add_argument('--max-trends', type=int, default=5,
                       help='Maximum number of trends to analyze (default: 5)')
    parser.add_argument('--deep-research', action='store_true',
                       help='Enable AI deep research (requires API keys)')
    parser.add_argument('--quick', action='store_true',
                       help='Quick mode - analyze top 3 trends only')

    args = parser.parse_args()

    # Quick mode override
    if args.quick:
        args.max_trends = 3

    print_banner()
    print_service_status()

    # Confirm if deep research requested but no API keys
    has_ai = Config.PERPLEXITY_API_KEY or Config.OPENAI_API_KEY or Config.ANTHROPIC_API_KEY

    if args.deep_research and not has_ai:
        print("⚠️  WARNING: Deep research requested but no API keys configured")
        print("   Analysis will proceed without AI research.")
        print()
        args.deep_research = False

    if args.deep_research:
        print("🧠 AI Deep Research: ENABLED")
        print("   This will use your API credits. Proceed? (y/n): ", end='')
        response = input().strip().lower()
        if response not in ['y', 'yes']:
            print("Exiting...")
            return
        print()

    # Run the analysis
    auto_analyzer = AutoTrendAnalyzer()

    try:
        auto_analyzer.run_auto_analysis(
            max_trends=args.max_trends,
            deep_research=args.deep_research
        )
    except KeyboardInterrupt:
        print("\n\n❌ Analysis interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
