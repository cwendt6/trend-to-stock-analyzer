"""
Automatic Trend Discovery Module
Discovers trending topics from multiple sources and ranks them by relevance

Sources:
- Google Trends
- News RSS feeds
- Reddit trending
- Twitter/X trending (if API key available)
- Financial news APIs
"""

import os
import time
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field
from collections import Counter
import re

try:
    from pytrends.request import TrendReq
    PYTRENDS_AVAILABLE = True
except ImportError:
    PYTRENDS_AVAILABLE = False

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

try:
    import feedparser
    FEEDPARSER_AVAILABLE = True
except ImportError:
    FEEDPARSER_AVAILABLE = False

try:
    from dotenv import load_dotenv
    load_dotenv()
except:
    pass


@dataclass
class TrendingTopic:
    """Represents a trending topic"""
    topic: str
    source: str
    score: float
    category: str = "general"
    mention_count: int = 0
    growth_rate: float = 0.0
    related_keywords: List[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class TrendDiscovery:
    """Discovers trending topics from multiple sources"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.setup_sources()

        # Financial keywords to prioritize
        self.financial_keywords = {
            'stock', 'market', 'nasdaq', 'dow', 'sp500', 'earnings',
            'ipo', 'merger', 'acquisition', 'revenue', 'profit', 'loss',
            'buy', 'sell', 'upgrade', 'downgrade', 'target', 'rally',
            'sell-off', 'bullish', 'bearish', 'dividend', 'shares'
        }

        # Categories for trend classification
        self.categories = {
            'technology': ['ai', 'tech', 'software', 'hardware', 'chip', 'semiconductor', 'cloud', 'cyber'],
            'healthcare': ['health', 'pharma', 'drug', 'medical', 'biotech', 'vaccine', 'treatment'],
            'finance': ['bank', 'fintech', 'payment', 'crypto', 'bitcoin', 'defi', 'trading'],
            'consumer': ['retail', 'consumer', 'shopping', 'ecommerce', 'brand', 'product'],
            'energy': ['energy', 'oil', 'gas', 'solar', 'renewable', 'electric', 'battery'],
            'automotive': ['car', 'auto', 'vehicle', 'ev', 'electric vehicle', 'tesla'],
            'entertainment': ['gaming', 'streaming', 'media', 'movie', 'music', 'social'],
        }

    def setup_sources(self):
        """Initialize trend sources"""
        if PYTRENDS_AVAILABLE:
            try:
                self.pytrends = TrendReq(hl='en-US', tz=360)
                self.logger.info("✅ Google Trends initialized")
            except Exception as e:
                self.logger.warning(f"Google Trends initialization failed: {e}")
                self.pytrends = None
        else:
            self.pytrends = None

    def discover_trends(self, max_trends: int = 20) -> List[TrendingTopic]:
        """Discover trending topics from all available sources"""
        self.logger.info("🔍 Starting trend discovery...")

        all_trends = []

        # Source 1: Google Trends
        all_trends.extend(self.get_google_trends())

        # Source 2: Financial News RSS
        all_trends.extend(self.get_financial_news_trends())

        # Source 3: Reddit trending
        all_trends.extend(self.get_reddit_trends())

        # Source 4: Tech news
        all_trends.extend(self.get_tech_news_trends())

        # Source 5: Market-specific trends
        all_trends.extend(self.get_market_trends())

        # Deduplicate and rank
        ranked_trends = self.rank_and_filter_trends(all_trends, max_trends)

        self.logger.info(f"✅ Discovered {len(ranked_trends)} trending topics")
        return ranked_trends

    def get_google_trends(self) -> List[TrendingTopic]:
        """Get trending topics from Google Trends"""
        trends = []

        if not self.pytrends:
            return trends

        try:
            # Get trending searches
            trending_searches = self.pytrends.trending_searches(pn='united_states')

            for trend in trending_searches[0].head(15).values:
                trends.append(TrendingTopic(
                    topic=str(trend),
                    source="google_trends",
                    score=0.8,
                    category=self.categorize_trend(str(trend))
                ))

            self.logger.info(f"📊 Found {len(trends)} Google Trends")
            time.sleep(2)  # Rate limiting

        except Exception as e:
            self.logger.warning(f"Google Trends error: {e}")

        return trends

    def get_financial_news_trends(self) -> List[TrendingTopic]:
        """Get trends from financial news RSS feeds"""
        trends = []

        if not FEEDPARSER_AVAILABLE or not REQUESTS_AVAILABLE:
            return trends

        feeds = [
            "https://www.reuters.com/markets/",
            "https://www.cnbc.com/id/100003114/device/rss/rss.html",
            "https://feeds.finance.yahoo.com/rss/2.0/headline",
        ]

        for feed_url in feeds:
            try:
                feed = feedparser.parse(feed_url)

                for entry in feed.entries[:10]:
                    title = entry.get('title', '')
                    trends.append(TrendingTopic(
                        topic=self.extract_main_topic(title),
                        source="financial_news",
                        score=0.7,
                        category="finance"
                    ))

                time.sleep(1)  # Rate limiting

            except Exception as e:
                self.logger.warning(f"News feed error for {feed_url}: {e}")
                continue

        self.logger.info(f"📰 Found {len(trends)} financial news trends")
        return trends

    def get_reddit_trends(self) -> List[TrendingTopic]:
        """Get trending topics from Reddit"""
        trends = []

        if not REQUESTS_AVAILABLE:
            return trends

        subreddits = ['wallstreetbets', 'stocks', 'investing', 'technology']

        for subreddit in subreddits:
            try:
                url = f"https://www.reddit.com/r/{subreddit}/hot.json?limit=25"
                headers = {'User-Agent': 'TrendAnalyzerPro/3.0'}

                response = requests.get(url, headers=headers, timeout=10)

                if response.status_code == 200:
                    data = response.json()
                    posts = data.get('data', {}).get('children', [])

                    for post in posts:
                        post_data = post.get('data', {})
                        title = post_data.get('title', '')
                        score = post_data.get('score', 0)

                        if score > 100:  # Only high-engagement posts
                            trends.append(TrendingTopic(
                                topic=self.extract_main_topic(title),
                                source=f"reddit_{subreddit}",
                                score=min(score / 10000, 1.0),  # Normalize
                                category=self.categorize_trend(title)
                            ))

                time.sleep(2)  # Rate limiting

            except Exception as e:
                self.logger.warning(f"Reddit error for r/{subreddit}: {e}")
                continue

        self.logger.info(f"🔥 Found {len(trends)} Reddit trends")
        return trends

    def get_tech_news_trends(self) -> List[TrendingTopic]:
        """Get trends from tech news sources"""
        trends = []

        if not FEEDPARSER_AVAILABLE:
            return trends

        tech_feeds = [
            "https://techcrunch.com/feed/",
            "https://www.theverge.com/rss/index.xml",
        ]

        for feed_url in tech_feeds:
            try:
                feed = feedparser.parse(feed_url)

                for entry in feed.entries[:15]:
                    title = entry.get('title', '')
                    trends.append(TrendingTopic(
                        topic=self.extract_main_topic(title),
                        source="tech_news",
                        score=0.6,
                        category="technology"
                    ))

                time.sleep(1)

            except Exception as e:
                self.logger.warning(f"Tech feed error: {e}")
                continue

        self.logger.info(f"💻 Found {len(trends)} tech news trends")
        return trends

    def get_market_trends(self) -> List[TrendingTopic]:
        """Get market-specific trends (movers, news, etc.)"""
        trends = []

        # This would integrate with market data APIs
        # For now, we'll use curated topics

        curated_trends = [
            "artificial intelligence chips",
            "electric vehicle sales",
            "cloud computing growth",
            "cybersecurity threats",
            "streaming service competition",
        ]

        for trend in curated_trends:
            trends.append(TrendingTopic(
                topic=trend,
                source="market_analysis",
                score=0.5,
                category=self.categorize_trend(trend)
            ))

        return trends

    def extract_main_topic(self, text: str) -> str:
        """Extract main topic from headline/title"""
        # Remove common news prefixes
        text = re.sub(r'^(BREAKING:|UPDATE:|EXCLUSIVE:)\s*', '', text, flags=re.IGNORECASE)

        # Remove extra whitespace
        text = ' '.join(text.split())

        # Limit length
        if len(text) > 80:
            # Try to cut at sentence boundary
            text = text[:80].rsplit('.', 1)[0]
            if len(text) < 20:
                text = text[:80]

        return text.strip()

    def categorize_trend(self, text: str) -> str:
        """Categorize a trend based on keywords"""
        text_lower = text.lower()

        for category, keywords in self.categories.items():
            if any(keyword in text_lower for keyword in keywords):
                return category

        return "general"

    def rank_and_filter_trends(self, trends: List[TrendingTopic], max_trends: int) -> List[TrendingTopic]:
        """Rank and filter trends to get the best ones"""

        # Group similar trends
        trend_groups = {}

        for trend in trends:
            # Simple similarity grouping by first 3 words
            key_words = ' '.join(trend.topic.lower().split()[:3])

            if key_words not in trend_groups:
                trend_groups[key_words] = []
            trend_groups[key_words].append(trend)

        # Consolidate groups
        consolidated = []
        for group in trend_groups.values():
            if not group:
                continue

            # Pick the best from each group
            best = max(group, key=lambda t: t.score)

            # Boost score if mentioned multiple times
            boost = min(len(group) * 0.1, 0.5)
            best.score += boost
            best.mention_count = len(group)

            consolidated.append(best)

        # Filter for financial relevance
        financial_trends = []
        other_trends = []

        for trend in consolidated:
            text_lower = trend.topic.lower()
            has_financial = any(kw in text_lower for kw in self.financial_keywords)

            if has_financial or trend.category in ['finance', 'technology', 'automotive', 'healthcare']:
                financial_trends.append(trend)
            else:
                other_trends.append(trend)

        # Prioritize financial trends
        ranked = financial_trends + other_trends

        # Sort by score
        ranked.sort(key=lambda t: t.score, reverse=True)

        # Return top N
        return ranked[:max_trends]

    def print_trends(self, trends: List[TrendingTopic]):
        """Print discovered trends in a nice format"""
        print("\n" + "="*80)
        print("🔥 DISCOVERED TRENDING TOPICS")
        print("="*80)
        print()

        for i, trend in enumerate(trends, 1):
            print(f"{i:2d}. {trend.topic}")
            print(f"    📊 Score: {trend.score:.2f} | 📁 Category: {trend.category} | 🔖 Source: {trend.source}")
            if trend.mention_count > 1:
                print(f"    💬 Mentioned {trend.mention_count} times across sources")
            print()

        print("="*80)


def main():
    """Test the trend discovery"""
    logging.basicConfig(level=logging.INFO)

    discovery = TrendDiscovery()
    trends = discovery.discover_trends(max_trends=15)
    discovery.print_trends(trends)

    return trends


if __name__ == "__main__":
    main()
