#!/usr/bin/env python3
"""
Trend-to-Stock Analyzer Pro v3.0
Main Entry Point

Usage:
    python main.py                           # Interactive mode
    python main.py "NVIDIA AI chips"         # Direct analysis
    python main.py --demo                    # Run demo with sample trends
"""

import sys
import os
from datetime import datetime

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

from trend_analyzer_pro import TrendAnalyzerPro, Config
from ib_report_generator import IBReportGenerator


def print_banner():
    """Print welcome banner"""
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    TREND-TO-STOCK ANALYZER PRO v3.0                          ║
║                 Investment Banking Grade Analysis                             ║
║                                                                              ║
║  Features: Multi-LLM Research | Social Sentiment | Technical Analysis        ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """)


def print_service_status():
    """Display which services are available"""
    services = Config.validate()

    print("🔌 Service Status:")
    print("-" * 50)

    service_info = {
        "perplexity": ("Perplexity Pro", "Real-time research with citations"),
        "openai": ("OpenAI GPT-4", "Advanced AI analysis"),
        "anthropic": ("Anthropic Claude", "Nuanced financial reasoning"),
        "twitter": ("Twitter/X API", "Real-time social sentiment")
    }

    for service, available in services.items():
        status = "✅ Connected" if available else "⚠️  Not configured"
        name, desc = service_info.get(service, (service, ""))
        print(f"  {status:20} {name:20} {desc}")

    print()

    if not any(services.values()):
        print("💡 TIP: The system works without API keys but with limited features.")
        print("   Add at least PERPLEXITY_API_KEY to .env for best results.")
        print("   See .env.example for setup instructions.")
        print()
    elif not services.get("perplexity"):
        print("💡 TIP: Add PERPLEXITY_API_KEY for real-time research capabilities.")
        print("   Cost: ~$20/month for Pro plan with API access")
        print()


def interactive_mode():
    """Run in interactive mode"""
    print_banner()
    print_service_status()

    print("🎯 Interactive Mode")
    print("-" * 50)
    print()

    # Get trend input
    print("Enter a trend to analyze (or 'quit' to exit):")
    print("Examples:")
    print("  - NVIDIA AI chips demand")
    print("  - Apple Vision Pro sales")
    print("  - Ozempic weight loss trend")
    print("  - Tesla Cybertruck")
    print()

    trend = input("Trend → ").strip()

    if not trend or trend.lower() == 'quit':
        print("Goodbye! 👋")
        return

    # Ask about deep research
    print()
    deep_research = False
    if Config.PERPLEXITY_API_KEY or Config.OPENAI_API_KEY or Config.ANTHROPIC_API_KEY:
        choice = input("Enable deep AI research? (uses API credits) [y/N]: ").strip().lower()
        deep_research = choice in ['y', 'yes']

    # Run analysis
    run_analysis(trend, deep_research)


def run_analysis(trend: str, deep_research: bool = False, generate_report: bool = True):
    """Run analysis on a trend"""
    print()
    print("="*80)
    print(f"🔍 ANALYZING: {trend}")
    print("="*80)
    print()

    try:
        # Initialize analyzer
        print("⚙️  Initializing analyzer...")
        analyzer = TrendAnalyzerPro()

        # Run analysis
        print(f"📊 Running analysis (deep_research={deep_research})...")
        print("   This may take 30-60 seconds...")
        print()

        report = analyzer.analyze_trend(trend, deep_research=deep_research)

        # Print report to console
        analyzer.print_report(report)

        # Generate Word document
        if generate_report:
            print()
            print("📄 Generating Investment Banking report...")

            try:
                generator = IBReportGenerator()
                doc_path = generator.generate_report(report)

                if doc_path:
                    print(f"✅ Report saved: {doc_path}")
                    print()
                else:
                    print("⚠️  Report generation skipped (python-docx not installed)")
                    print("   Install with: pip install python-docx")
                    print()
            except Exception as e:
                print(f"⚠️  Report generation failed: {e}")
                print()

        print("="*80)
        print("✅ Analysis complete!")
        print("="*80)

    except KeyboardInterrupt:
        print()
        print("❌ Analysis interrupted by user")
        print()
    except Exception as e:
        print()
        print(f"❌ Error during analysis: {e}")
        print()
        import traceback
        traceback.print_exc()


def run_demo():
    """Run demo with sample trends"""
    print_banner()
    print_service_status()

    print("🎬 DEMO MODE - Analyzing sample trends")
    print("="*80)
    print()

    demo_trends = [
        "NVIDIA AI chips demand",
        "Apple Vision Pro",
        "Tesla Cybertruck sales"
    ]

    # Ask which trend to demo
    print("Select a trend to analyze:")
    for i, trend in enumerate(demo_trends, 1):
        print(f"  {i}. {trend}")
    print()

    try:
        choice = input("Enter number (1-3) or press Enter for first: ").strip()
        if not choice:
            idx = 0
        else:
            idx = int(choice) - 1
            if idx < 0 or idx >= len(demo_trends):
                idx = 0
    except:
        idx = 0

    selected_trend = demo_trends[idx]

    # Run with basic analysis (no API costs)
    run_analysis(selected_trend, deep_research=False)


def main():
    """Main entry point"""
    # Check command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] in ['--help', '-h']:
            print(__doc__)
            return

        if sys.argv[1] in ['--demo', '-d']:
            run_demo()
            return

        # Treat first argument as trend
        trend = ' '.join(sys.argv[1:])

        # Determine if we should use deep research
        deep_research = False
        if Config.PERPLEXITY_API_KEY:
            deep_research = True

        print_banner()
        print_service_status()
        run_analysis(trend, deep_research)
    else:
        # Interactive mode
        interactive_mode()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        print("👋 Goodbye!")
        print()
