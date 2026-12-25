"""
Trend-to-Stock Analyzer Pro v3.0
Investment Banking Grade Analysis with AI Research Integration

Features:
- Perplexity Pro API for real-time research
- Multi-LLM support (OpenAI, Anthropic, local models)
- Real-time social sentiment (X/Twitter, Reddit, StockTwits)
- Investment banking quality report generation
- Technical analysis indicators
- Risk assessment framework

Author: Cole
License: MIT
"""

import os
import json
import sqlite3
import hashlib
import time
import logging
import re
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field, asdict
from urllib.parse import quote_plus
from abc import ABC, abstractmethod
from enum import Enum
import warnings
warnings.filterwarnings('ignore')

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
    DOTENV_AVAILABLE = True
except ImportError:
    DOTENV_AVAILABLE = False

# Core imports
import numpy as np

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False


# =============================================================================
# CONFIGURATION
# =============================================================================

class Config:
    """Central configuration management"""
    
    # API Keys (load from environment)
    PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY", "")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    TWITTER_BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN", "")
    
    # Models (override in .env when a provider retires one)
    OPENAI_MODEL = os.getenv("OPENAI_MODEL") or "gpt-6.1-terra"
    ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL") or "claude-sonnet-5-6"
    
    # Rate Limits (per hour)
    PERPLEXITY_RATE_LIMIT = 100  # Adjust based on your plan
    OPENAI_RATE_LIMIT = 500
    
    # Database
    DB_PATH = "data/trend_analyzer_pro.db"
    
    # Analysis Settings
    MAX_COMPANIES_PER_TREND = 10
    SENTIMENT_LOOKBACK_HOURS = 24
    TECHNICAL_LOOKBACK_DAYS = 90
    
    # Report Settings
    REPORT_OUTPUT_DIR = "reports"
    
    @classmethod
    def validate(cls) -> Dict[str, bool]:
        """Validate which services are available"""
        return {
            "perplexity": bool(cls.PERPLEXITY_API_KEY),
            "openai": bool(cls.OPENAI_API_KEY),
            "anthropic": bool(cls.ANTHROPIC_API_KEY),
            "twitter": bool(cls.TWITTER_BEARER_TOKEN),
        }


# =============================================================================
# DATA MODELS
# =============================================================================

class SignalStrength(Enum):
    STRONG_BUY = "Strong Buy"
    BUY = "Buy"
    HOLD = "Hold"
    SELL = "Sell"
    STRONG_SELL = "Strong Sell"


class RiskLevel(Enum):
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"
    VERY_HIGH = "Very High"


@dataclass
class SocialSentiment:
    """Social media sentiment data"""
    source: str  # twitter, reddit, stocktwits
    mention_count: int = 0
    positive_ratio: float = 0.5
    negative_ratio: float = 0.5
    neutral_ratio: float = 0.0
    trending_score: float = 0.0
    key_influencers: List[str] = field(default_factory=list)
    sample_posts: List[str] = field(default_factory=list)
    timestamp: str = ""


@dataclass
class TechnicalIndicators:
    """Technical analysis indicators"""
    # Price Action
    current_price: float = 0.0
    price_change_1d: float = 0.0
    price_change_5d: float = 0.0
    price_change_1m: float = 0.0
    price_change_3m: float = 0.0
    
    # Moving Averages
    sma_20: float = 0.0
    sma_50: float = 0.0
    sma_200: float = 0.0
    ema_12: float = 0.0
    ema_26: float = 0.0
    
    # Momentum
    rsi_14: float = 50.0
    macd: float = 0.0
    macd_signal: float = 0.0
    macd_histogram: float = 0.0
    
    # Volatility
    volatility_20d: float = 0.0
    beta: float = 1.0
    atr_14: float = 0.0
    
    # Volume
    avg_volume_20d: int = 0
    volume_ratio: float = 1.0
    
    # Support/Resistance
    support_level: float = 0.0
    resistance_level: float = 0.0
    
    # Signals
    ma_signal: str = "Neutral"
    rsi_signal: str = "Neutral"
    macd_signal_str: str = "Neutral"
    overall_technical_signal: str = "Neutral"


@dataclass
class FundamentalData:
    """Fundamental analysis data"""
    market_cap: float = 0.0
    pe_ratio: float = 0.0
    forward_pe: float = 0.0
    peg_ratio: float = 0.0
    price_to_book: float = 0.0
    price_to_sales: float = 0.0
    
    revenue_growth: float = 0.0
    earnings_growth: float = 0.0
    profit_margin: float = 0.0
    operating_margin: float = 0.0
    
    debt_to_equity: float = 0.0
    current_ratio: float = 0.0
    
    dividend_yield: float = 0.0
    payout_ratio: float = 0.0
    
    analyst_rating: str = "Hold"
    price_target: float = 0.0
    
    
@dataclass 
class AIResearchInsight:
    """AI-generated research insight"""
    source: str  # perplexity, openai, anthropic
    query: str
    summary: str
    key_points: List[str] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)
    confidence: float = 0.0
    timestamp: str = ""
    raw_response: str = ""


@dataclass
class RiskAssessment:
    """Comprehensive risk assessment"""
    overall_risk: RiskLevel = RiskLevel.MODERATE
    risk_score: float = 50.0  # 0-100
    
    # Risk Factors
    market_risk: float = 50.0
    liquidity_risk: float = 50.0
    volatility_risk: float = 50.0
    sentiment_risk: float = 50.0
    fundamental_risk: float = 50.0
    
    # Specific Risks
    risk_factors: List[str] = field(default_factory=list)
    mitigating_factors: List[str] = field(default_factory=list)
    
    # Scenario Analysis
    bull_case_target: float = 0.0
    base_case_target: float = 0.0
    bear_case_target: float = 0.0


@dataclass
class CompanyAnalysis:
    """Complete company analysis"""
    ticker: str
    company_name: str
    sector: str
    industry: str
    
    # Mapping Info
    trend_relevance: float = 0.0
    mapping_type: str = ""
    mapping_rationale: str = ""
    
    # Analysis Components
    technicals: TechnicalIndicators = field(default_factory=TechnicalIndicators)
    fundamentals: FundamentalData = field(default_factory=FundamentalData)
    social_sentiment: List[SocialSentiment] = field(default_factory=list)
    ai_insights: List[AIResearchInsight] = field(default_factory=list)
    risk_assessment: RiskAssessment = field(default_factory=RiskAssessment)
    
    # Investment Thesis
    investment_thesis: str = ""
    signal: SignalStrength = SignalStrength.HOLD
    confidence_score: float = 0.0
    
    # Catalysts
    near_term_catalysts: List[str] = field(default_factory=list)
    long_term_catalysts: List[str] = field(default_factory=list)


@dataclass
class TrendAnalysisReport:
    """Complete trend analysis report"""
    trend: str
    analysis_timestamp: str
    
    # Trend Metrics
    search_volume: int = 0
    growth_rate: float = 0.0
    trend_momentum: str = "stable"
    trend_classification: str = "general"
    
    # Sentiment
    overall_sentiment: str = "neutral"
    sentiment_score: float = 0.0
    
    # Companies
    mapped_companies: List[CompanyAnalysis] = field(default_factory=list)
    
    # AI Research
    trend_research: List[AIResearchInsight] = field(default_factory=list)
    
    # Executive Summary
    executive_summary: str = ""
    key_findings: List[str] = field(default_factory=list)
    investment_implications: List[str] = field(default_factory=list)
    
    # Recommendations
    top_picks: List[str] = field(default_factory=list)
    avoid_list: List[str] = field(default_factory=list)


# =============================================================================
# AI RESEARCH PROVIDERS
# =============================================================================

class AIResearchProvider(ABC):
    """Abstract base class for AI research providers"""
    
    @abstractmethod
    def research(self, query: str, context: str = "") -> AIResearchInsight:
        pass
    
    @abstractmethod
    def analyze_company(self, ticker: str, company_name: str) -> AIResearchInsight:
        pass
    
    @abstractmethod
    def generate_investment_thesis(self, data: Dict) -> str:
        pass


class PerplexityResearch(AIResearchProvider):
    """Perplexity Pro API integration for real-time research"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or Config.PERPLEXITY_API_KEY
        self.base_url = "https://api.perplexity.ai/chat/completions"
        self.model = "sonar-pro"  # Best for research with citations
        self.logger = logging.getLogger(__name__)
        
    def _make_request(self, messages: List[Dict], temperature: float = 0.2) -> Dict:
        """Make API request to Perplexity"""
        if not self.api_key:
            return {"error": "No API key configured"}
            
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 2000,
        }
        
        try:
            response = requests.post(
                self.base_url,
                headers=headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Perplexity API error: {e}")
            return {"error": str(e)}
            
    def research(self, query: str, context: str = "") -> AIResearchInsight:
        """Conduct research on a topic"""
        system_prompt = """You are a senior financial research analyst. Provide comprehensive, 
        accurate research with specific data points, recent news, and market implications. 
        Always cite sources and be specific about dates and figures."""
        
        user_prompt = f"""Research the following topic for investment analysis:

Topic: {query}

{f'Additional Context: {context}' if context else ''}

Provide:
1. Executive summary (2-3 sentences)
2. Key findings (bullet points)
3. Recent developments (with dates)
4. Market implications
5. Risk factors
6. Sources"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        result = self._make_request(messages)
        
        if "error" in result:
            return AIResearchInsight(
                source="perplexity",
                query=query,
                summary=f"Research unavailable: {result['error']}",
                timestamp=datetime.now().isoformat()
            )
            
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
        
        # Parse the response
        key_points = []
        sources = []
        
        # Extract bullet points
        for line in content.split("\n"):
            line = line.strip()
            if line.startswith(("•", "-", "*", "1.", "2.", "3.", "4.", "5.")):
                key_points.append(line.lstrip("•-*0123456789. "))
                
        # Extract URLs/sources
        import re
        urls = re.findall(r'https?://[^\s\)]+', content)
        sources = list(set(urls))[:5]
        
        return AIResearchInsight(
            source="perplexity",
            query=query,
            summary=content[:500] + "..." if len(content) > 500 else content,
            key_points=key_points[:10],
            sources=sources,
            confidence=0.85,
            timestamp=datetime.now().isoformat(),
            raw_response=content
        )
        
    def analyze_company(self, ticker: str, company_name: str) -> AIResearchInsight:
        """Deep dive analysis on a specific company"""
        query = f"""Analyze {company_name} ({ticker}) for investment purposes:

1. Recent news and developments (last 30 days)
2. Upcoming catalysts (earnings, product launches, regulatory)
3. Competitive position and market share trends
4. Management commentary and guidance
5. Analyst ratings and price targets
6. Key risks and concerns
7. Bull and bear cases"""

        return self.research(query)
        
    def analyze_trend_impact(self, trend: str, ticker: str, company_name: str) -> AIResearchInsight:
        """Analyze how a specific trend impacts a company"""
        query = f"""How does the trend "{trend}" impact {company_name} ({ticker})?

Analyze:
1. Direct revenue/business impact
2. Competitive implications
3. Timeline of impact (immediate vs long-term)
4. Quantifiable metrics if available
5. Historical precedents
6. Risk factors specific to this trend"""

        return self.research(query, context=f"Company: {company_name}, Sector analysis")
        
    def generate_investment_thesis(self, data: Dict) -> str:
        """Generate investment thesis from analysis data"""
        prompt = f"""Based on the following analysis data, generate a professional 
investment thesis suitable for an institutional investor:

Company: {data.get('company_name')} ({data.get('ticker')})
Sector: {data.get('sector')}
Trend: {data.get('trend')}
Technical Signal: {data.get('technical_signal')}
Sentiment: {data.get('sentiment')}
Risk Level: {data.get('risk_level')}

Key Metrics:
- Price Change (1M): {data.get('price_change_1m', 'N/A')}%
- RSI: {data.get('rsi', 'N/A')}
- Volume Ratio: {data.get('volume_ratio', 'N/A')}x

Generate:
1. Investment thesis (3-4 sentences)
2. Key catalysts
3. Risk factors
4. Position sizing recommendation
5. Entry/exit strategy"""

        result = self.research(prompt)
        return result.raw_response if result.raw_response else result.summary


class OpenAIResearch(AIResearchProvider):
    """OpenAI GPT integration for analysis"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or Config.OPENAI_API_KEY
        self.client = None
        if OPENAI_AVAILABLE and self.api_key:
            self.client = OpenAI(api_key=self.api_key)
        self.model = Config.OPENAI_MODEL
        self.logger = logging.getLogger(__name__)
        
    def _chat(self, messages: List[Dict]) -> str:
        """Make chat completion request"""
        if not self.client:
            return "OpenAI not configured"
            
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_completion_tokens=16000  # includes reasoning tokens
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            self.logger.error(f"OpenAI error: {e}")
            return f"Error: {e}"
            
    def research(self, query: str, context: str = "") -> AIResearchInsight:
        """Research using GPT-4"""
        messages = [
            {"role": "system", "content": "You are a senior equity research analyst at a top investment bank."},
            {"role": "user", "content": f"Research: {query}\n\nContext: {context}"}
        ]
        
        content = self._chat(messages)
        
        return AIResearchInsight(
            source="openai",
            query=query,
            summary=content[:500],
            key_points=self._extract_points(content),
            confidence=0.80,
            timestamp=datetime.now().isoformat(),
            raw_response=content
        )
        
    def analyze_company(self, ticker: str, company_name: str) -> AIResearchInsight:
        """Analyze company using GPT-4"""
        return self.research(f"Investment analysis of {company_name} ({ticker})")
        
    def generate_investment_thesis(self, data: Dict) -> str:
        """Generate thesis using GPT-4"""
        messages = [
            {"role": "system", "content": "Generate institutional-quality investment thesis."},
            {"role": "user", "content": json.dumps(data, indent=2)}
        ]
        return self._chat(messages)
        
    def _extract_points(self, text: str) -> List[str]:
        """Extract bullet points from text"""
        points = []
        for line in text.split("\n"):
            line = line.strip()
            if line.startswith(("•", "-", "*", "1.", "2.", "3.")):
                points.append(line.lstrip("•-*0123456789. "))
        return points[:10]


class AnthropicResearch(AIResearchProvider):
    """Anthropic Claude integration"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or Config.ANTHROPIC_API_KEY
        self.client = None
        if ANTHROPIC_AVAILABLE and self.api_key:
            self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model = Config.ANTHROPIC_MODEL
        self.logger = logging.getLogger(__name__)
        
    def _chat(self, prompt: str, system: str = "") -> str:
        """Make Claude request"""
        if not self.client:
            return "Anthropic not configured"
            
        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=16000,  # includes thinking tokens
                system=system or "You are a senior financial analyst.",
                messages=[{"role": "user", "content": prompt}]
            )
            if message.stop_reason == "refusal":
                return "Error: the model declined this request"
            # Thinking blocks can come first, so pick out the text blocks
            return "".join(b.text for b in message.content if b.type == "text")
        except Exception as e:
            self.logger.error(f"Anthropic error: {e}")
            return f"Error: {e}"
            
    def research(self, query: str, context: str = "") -> AIResearchInsight:
        """Research using Claude"""
        content = self._chat(
            f"Research: {query}\n\nContext: {context}",
            "You are a senior equity research analyst. Provide detailed, accurate analysis."
        )
        
        return AIResearchInsight(
            source="anthropic",
            query=query,
            summary=content[:500],
            key_points=self._extract_points(content),
            confidence=0.82,
            timestamp=datetime.now().isoformat(),
            raw_response=content
        )
        
    def analyze_company(self, ticker: str, company_name: str) -> AIResearchInsight:
        return self.research(f"Investment analysis: {company_name} ({ticker})")
        
    def generate_investment_thesis(self, data: Dict) -> str:
        return self._chat(
            f"Generate investment thesis:\n{json.dumps(data, indent=2)}",
            "Generate institutional-quality investment thesis."
        )
        
    def _extract_points(self, text: str) -> List[str]:
        points = []
        for line in text.split("\n"):
            line = line.strip()
            if line.startswith(("•", "-", "*", "1.", "2.", "3.")):
                points.append(line.lstrip("•-*0123456789. "))
        return points[:10]


# =============================================================================
# SOCIAL SENTIMENT PROVIDERS
# =============================================================================

class SocialSentimentProvider(ABC):
    """Abstract base for social sentiment providers"""
    
    @abstractmethod
    def get_sentiment(self, query: str, ticker: str = None) -> SocialSentiment:
        pass


class TwitterSentiment(SocialSentimentProvider):
    """X/Twitter sentiment analysis"""
    
    def __init__(self, bearer_token: str = None):
        self.bearer_token = bearer_token or Config.TWITTER_BEARER_TOKEN
        self.base_url = "https://api.twitter.com/2"
        self.logger = logging.getLogger(__name__)
        
    def get_sentiment(self, query: str, ticker: str = None) -> SocialSentiment:
        """Get Twitter sentiment for query"""
        # Note: Requires Twitter API v2 access
        if not self.bearer_token:
            return self._fallback_sentiment(query, "twitter")
            
        headers = {"Authorization": f"Bearer {self.bearer_token}"}
        
        # Build search query
        search_query = f"{query} -is:retweet lang:en"
        if ticker:
            search_query = f"${ticker} OR {query} -is:retweet lang:en"
            
        params = {
            "query": search_query,
            "max_results": 100,
            "tweet.fields": "created_at,public_metrics,author_id"
        }
        
        try:
            response = requests.get(
                f"{self.base_url}/tweets/search/recent",
                headers=headers,
                params=params,
                timeout=30
            )
            
            if response.status_code != 200:
                return self._fallback_sentiment(query, "twitter")
                
            data = response.json()
            tweets = data.get("data", [])
            
            return self._analyze_tweets(tweets, query)
            
        except Exception as e:
            self.logger.error(f"Twitter API error: {e}")
            return self._fallback_sentiment(query, "twitter")
            
    def _analyze_tweets(self, tweets: List[Dict], query: str) -> SocialSentiment:
        """Analyze tweet sentiment"""
        if not tweets:
            return self._fallback_sentiment(query, "twitter")
            
        # Simple keyword-based sentiment
        positive_words = {'bullish', 'buy', 'long', 'moon', 'rocket', 'gain', 'profit', 'up', 'growth', 'beat'}
        negative_words = {'bearish', 'sell', 'short', 'crash', 'dump', 'loss', 'down', 'miss', 'fail', 'drop'}
        
        positive = 0
        negative = 0
        neutral = 0
        
        sample_posts = []
        
        for tweet in tweets[:100]:
            text = tweet.get("text", "").lower()
            
            pos_count = sum(1 for w in positive_words if w in text)
            neg_count = sum(1 for w in negative_words if w in text)
            
            if pos_count > neg_count:
                positive += 1
            elif neg_count > pos_count:
                negative += 1
            else:
                neutral += 1
                
            if len(sample_posts) < 5:
                sample_posts.append(tweet.get("text", "")[:200])
                
        total = positive + negative + neutral
        
        return SocialSentiment(
            source="twitter",
            mention_count=len(tweets),
            positive_ratio=positive / total if total > 0 else 0.5,
            negative_ratio=negative / total if total > 0 else 0.5,
            neutral_ratio=neutral / total if total > 0 else 0.0,
            trending_score=min(len(tweets) / 100, 1.0),
            sample_posts=sample_posts,
            timestamp=datetime.now().isoformat()
        )
        
    def _fallback_sentiment(self, query: str, source: str) -> SocialSentiment:
        """Return neutral sentiment when API unavailable"""
        return SocialSentiment(
            source=source,
            mention_count=0,
            positive_ratio=0.5,
            negative_ratio=0.5,
            timestamp=datetime.now().isoformat()
        )


class RedditSentiment(SocialSentimentProvider):
    """Reddit sentiment from finance subreddits"""
    
    def __init__(self):
        self.subreddits = ["wallstreetbets", "stocks", "investing", "stockmarket"]
        self.logger = logging.getLogger(__name__)
        
    def get_sentiment(self, query: str, ticker: str = None) -> SocialSentiment:
        """Get Reddit sentiment"""
        # Use Reddit's public JSON API (no auth needed)
        all_posts = []
        
        for subreddit in self.subreddits:
            try:
                url = f"https://www.reddit.com/r/{subreddit}/search.json"
                params = {
                    "q": ticker or query,
                    "sort": "new",
                    "limit": 25,
                    "t": "day"
                }
                headers = {"User-Agent": "TrendAnalyzer/3.0"}
                
                response = requests.get(url, params=params, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    posts = data.get("data", {}).get("children", [])
                    all_posts.extend([p.get("data", {}) for p in posts])
                    
                time.sleep(1)  # Rate limiting
                
            except Exception as e:
                self.logger.warning(f"Reddit error for r/{subreddit}: {e}")
                continue
                
        return self._analyze_posts(all_posts, query)
        
    def _analyze_posts(self, posts: List[Dict], query: str) -> SocialSentiment:
        """Analyze Reddit posts"""
        if not posts:
            return SocialSentiment(
                source="reddit",
                timestamp=datetime.now().isoformat()
            )
            
        positive_words = {'bullish', 'buy', 'calls', 'moon', 'rocket', 'gain', 'tendies', 'print'}
        negative_words = {'bearish', 'sell', 'puts', 'crash', 'dump', 'loss', 'bag', 'rip'}
        
        positive = negative = neutral = 0
        sample_posts = []
        total_score = 0
        
        for post in posts:
            text = f"{post.get('title', '')} {post.get('selftext', '')}".lower()
            score = post.get('score', 0)
            total_score += score
            
            pos_count = sum(1 for w in positive_words if w in text)
            neg_count = sum(1 for w in negative_words if w in text)
            
            if pos_count > neg_count:
                positive += 1
            elif neg_count > pos_count:
                negative += 1
            else:
                neutral += 1
                
            if len(sample_posts) < 5:
                sample_posts.append(post.get('title', '')[:200])
                
        total = positive + negative + neutral
        
        return SocialSentiment(
            source="reddit",
            mention_count=len(posts),
            positive_ratio=positive / total if total > 0 else 0.5,
            negative_ratio=negative / total if total > 0 else 0.5,
            neutral_ratio=neutral / total if total > 0 else 0.0,
            trending_score=min(total_score / 1000, 1.0),
            sample_posts=sample_posts,
            timestamp=datetime.now().isoformat()
        )


class StockTwitsSentiment(SocialSentimentProvider):
    """StockTwits sentiment analysis"""
    
    def __init__(self):
        self.base_url = "https://api.stocktwits.com/api/2"
        self.logger = logging.getLogger(__name__)
        
    def get_sentiment(self, query: str, ticker: str = None) -> SocialSentiment:
        """Get StockTwits sentiment for a ticker"""
        if not ticker:
            return SocialSentiment(source="stocktwits", timestamp=datetime.now().isoformat())
            
        try:
            url = f"{self.base_url}/streams/symbol/{ticker}.json"
            response = requests.get(url, timeout=10)
            
            if response.status_code != 200:
                return SocialSentiment(source="stocktwits", timestamp=datetime.now().isoformat())
                
            data = response.json()
            messages = data.get("messages", [])
            
            bullish = sum(1 for m in messages if m.get("entities", {}).get("sentiment", {}).get("basic") == "Bullish")
            bearish = sum(1 for m in messages if m.get("entities", {}).get("sentiment", {}).get("basic") == "Bearish")
            total = len(messages)
            
            sample_posts = [m.get("body", "")[:200] for m in messages[:5]]
            
            return SocialSentiment(
                source="stocktwits",
                mention_count=total,
                positive_ratio=bullish / total if total > 0 else 0.5,
                negative_ratio=bearish / total if total > 0 else 0.5,
                trending_score=data.get("symbol", {}).get("watchlist_count", 0) / 10000,
                sample_posts=sample_posts,
                timestamp=datetime.now().isoformat()
            )
            
        except Exception as e:
            self.logger.warning(f"StockTwits error: {e}")
            return SocialSentiment(source="stocktwits", timestamp=datetime.now().isoformat())


# =============================================================================
# TECHNICAL ANALYSIS ENGINE
# =============================================================================

class TechnicalAnalyzer:
    """Technical analysis engine"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
    def analyze(self, ticker: str) -> TechnicalIndicators:
        """Perform full technical analysis"""
        if not YFINANCE_AVAILABLE:
            return TechnicalIndicators()
            
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period="6mo")
            
            if hist.empty or len(hist) < 20:
                return TechnicalIndicators()
                
            indicators = TechnicalIndicators()
            
            # Price Data
            indicators.current_price = float(hist['Close'].iloc[-1])
            
            if len(hist) >= 2:
                indicators.price_change_1d = self._pct_change(hist['Close'], 1)
            if len(hist) >= 5:
                indicators.price_change_5d = self._pct_change(hist['Close'], 5)
            if len(hist) >= 21:
                indicators.price_change_1m = self._pct_change(hist['Close'], 21)
            if len(hist) >= 63:
                indicators.price_change_3m = self._pct_change(hist['Close'], 63)
                
            # Moving Averages
            if len(hist) >= 20:
                indicators.sma_20 = float(hist['Close'].rolling(20).mean().iloc[-1])
            if len(hist) >= 50:
                indicators.sma_50 = float(hist['Close'].rolling(50).mean().iloc[-1])
            if len(hist) >= 200:
                indicators.sma_200 = float(hist['Close'].rolling(200).mean().iloc[-1])
                
            # EMA
            if len(hist) >= 12:
                indicators.ema_12 = float(hist['Close'].ewm(span=12).mean().iloc[-1])
            if len(hist) >= 26:
                indicators.ema_26 = float(hist['Close'].ewm(span=26).mean().iloc[-1])
                
            # RSI
            indicators.rsi_14 = self._calculate_rsi(hist['Close'], 14)
            
            # MACD
            if len(hist) >= 26:
                macd_data = self._calculate_macd(hist['Close'])
                indicators.macd = macd_data['macd']
                indicators.macd_signal = macd_data['signal']
                indicators.macd_histogram = macd_data['histogram']
                
            # Volatility
            if len(hist) >= 20:
                returns = hist['Close'].pct_change().dropna()
                indicators.volatility_20d = float(returns.tail(20).std() * np.sqrt(252) * 100)
                
            # ATR
            indicators.atr_14 = self._calculate_atr(hist, 14)
            
            # Volume
            indicators.avg_volume_20d = int(hist['Volume'].tail(20).mean())
            if indicators.avg_volume_20d > 0:
                indicators.volume_ratio = hist['Volume'].iloc[-1] / indicators.avg_volume_20d
                
            # Support/Resistance
            indicators.support_level = float(hist['Low'].tail(20).min())
            indicators.resistance_level = float(hist['High'].tail(20).max())
            
            # Beta
            try:
                info = stock.info
                indicators.beta = info.get('beta', 1.0) or 1.0
            except:
                indicators.beta = 1.0
                
            # Generate signals
            indicators.ma_signal = self._ma_signal(indicators)
            indicators.rsi_signal = self._rsi_signal(indicators.rsi_14)
            indicators.macd_signal_str = self._macd_signal(indicators)
            indicators.overall_technical_signal = self._overall_signal(indicators)
            
            return indicators
            
        except Exception as e:
            self.logger.error(f"Technical analysis error for {ticker}: {e}")
            return TechnicalIndicators()
            
    def _pct_change(self, series, periods: int) -> float:
        """Calculate percentage change"""
        if len(series) <= periods:
            return 0.0
        return float((series.iloc[-1] / series.iloc[-periods-1] - 1) * 100)
        
    def _calculate_rsi(self, prices, period: int = 14) -> float:
        """Calculate RSI"""
        if len(prices) < period + 1:
            return 50.0
            
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        return float(rsi.iloc[-1]) if not np.isnan(rsi.iloc[-1]) else 50.0
        
    def _calculate_macd(self, prices) -> Dict:
        """Calculate MACD"""
        ema_12 = prices.ewm(span=12).mean()
        ema_26 = prices.ewm(span=26).mean()
        macd = ema_12 - ema_26
        signal = macd.ewm(span=9).mean()
        histogram = macd - signal
        
        return {
            'macd': float(macd.iloc[-1]),
            'signal': float(signal.iloc[-1]),
            'histogram': float(histogram.iloc[-1])
        }
        
    def _calculate_atr(self, hist, period: int = 14) -> float:
        """Calculate Average True Range"""
        if len(hist) < period:
            return 0.0
            
        high = hist['High']
        low = hist['Low']
        close = hist['Close']
        
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(period).mean()
        
        return float(atr.iloc[-1]) if not np.isnan(atr.iloc[-1]) else 0.0
        
    def _ma_signal(self, ind: TechnicalIndicators) -> str:
        """Generate moving average signal"""
        if ind.current_price <= 0:
            return "Neutral"
            
        bullish = 0
        bearish = 0
        
        if ind.sma_20 > 0:
            if ind.current_price > ind.sma_20:
                bullish += 1
            else:
                bearish += 1
                
        if ind.sma_50 > 0:
            if ind.current_price > ind.sma_50:
                bullish += 1
            else:
                bearish += 1
                
        if ind.sma_200 > 0:
            if ind.current_price > ind.sma_200:
                bullish += 2  # More weight
            else:
                bearish += 2
                
        if bullish > bearish + 1:
            return "Bullish"
        elif bearish > bullish + 1:
            return "Bearish"
        return "Neutral"
        
    def _rsi_signal(self, rsi: float) -> str:
        """Generate RSI signal"""
        if rsi >= 70:
            return "Overbought"
        elif rsi <= 30:
            return "Oversold"
        elif rsi >= 60:
            return "Bullish"
        elif rsi <= 40:
            return "Bearish"
        return "Neutral"
        
    def _macd_signal(self, ind: TechnicalIndicators) -> str:
        """Generate MACD signal"""
        if ind.macd_histogram > 0 and ind.macd > ind.macd_signal:
            return "Bullish"
        elif ind.macd_histogram < 0 and ind.macd < ind.macd_signal:
            return "Bearish"
        return "Neutral"
        
    def _overall_signal(self, ind: TechnicalIndicators) -> str:
        """Generate overall technical signal"""
        signals = [ind.ma_signal, ind.rsi_signal, ind.macd_signal_str]
        
        bullish = sum(1 for s in signals if s in ["Bullish", "Oversold"])
        bearish = sum(1 for s in signals if s in ["Bearish", "Overbought"])
        
        if bullish >= 2:
            return "Bullish"
        elif bearish >= 2:
            return "Bearish"
        return "Neutral"


# =============================================================================
# FUNDAMENTAL ANALYZER
# =============================================================================

class FundamentalAnalyzer:
    """Fundamental analysis engine"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
    def analyze(self, ticker: str) -> FundamentalData:
        """Get fundamental data"""
        if not YFINANCE_AVAILABLE:
            return FundamentalData()
            
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            
            return FundamentalData(
                market_cap=info.get('marketCap', 0) / 1e9,  # In billions
                pe_ratio=info.get('trailingPE', 0) or 0,
                forward_pe=info.get('forwardPE', 0) or 0,
                peg_ratio=info.get('pegRatio', 0) or 0,
                price_to_book=info.get('priceToBook', 0) or 0,
                price_to_sales=info.get('priceToSalesTrailing12Months', 0) or 0,
                revenue_growth=info.get('revenueGrowth', 0) * 100 if info.get('revenueGrowth') else 0,
                earnings_growth=info.get('earningsGrowth', 0) * 100 if info.get('earningsGrowth') else 0,
                profit_margin=info.get('profitMargins', 0) * 100 if info.get('profitMargins') else 0,
                operating_margin=info.get('operatingMargins', 0) * 100 if info.get('operatingMargins') else 0,
                debt_to_equity=info.get('debtToEquity', 0) or 0,
                current_ratio=info.get('currentRatio', 0) or 0,
                dividend_yield=info.get('dividendYield', 0) * 100 if info.get('dividendYield') else 0,
                analyst_rating=info.get('recommendationKey', 'hold').title(),
                price_target=info.get('targetMeanPrice', 0) or 0
            )
            
        except Exception as e:
            self.logger.error(f"Fundamental analysis error for {ticker}: {e}")
            return FundamentalData()


# =============================================================================
# RISK ASSESSMENT ENGINE
# =============================================================================

class RiskAssessor:
    """Risk assessment engine"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
    def assess(self, technicals: TechnicalIndicators, fundamentals: FundamentalData,
               sentiment: List[SocialSentiment]) -> RiskAssessment:
        """Perform comprehensive risk assessment"""
        
        risk = RiskAssessment()
        risk_factors = []
        mitigating_factors = []
        
        # Volatility Risk
        if technicals.volatility_20d > 50:
            risk.volatility_risk = 80
            risk_factors.append(f"High volatility ({technicals.volatility_20d:.1f}% annualized)")
        elif technicals.volatility_20d > 30:
            risk.volatility_risk = 60
        elif technicals.volatility_20d > 15:
            risk.volatility_risk = 40
        else:
            risk.volatility_risk = 20
            mitigating_factors.append("Low volatility profile")
            
        # Market Risk (Beta)
        if technicals.beta > 1.5:
            risk.market_risk = 75
            risk_factors.append(f"High beta ({technicals.beta:.2f}) - amplified market movements")
        elif technicals.beta > 1.2:
            risk.market_risk = 60
        elif technicals.beta > 0.8:
            risk.market_risk = 45
        else:
            risk.market_risk = 30
            mitigating_factors.append("Defensive beta profile")
            
        # Liquidity Risk
        if technicals.avg_volume_20d < 100000:
            risk.liquidity_risk = 80
            risk_factors.append("Low liquidity - potential slippage")
        elif technicals.avg_volume_20d < 500000:
            risk.liquidity_risk = 50
        else:
            risk.liquidity_risk = 20
            mitigating_factors.append("High liquidity")
            
        # Fundamental Risk
        fund_risk = 50
        if fundamentals.pe_ratio > 50 or fundamentals.pe_ratio < 0:
            fund_risk += 15
            risk_factors.append("Elevated valuation risk")
        if fundamentals.debt_to_equity > 200:
            fund_risk += 15
            risk_factors.append("High leverage")
        if fundamentals.profit_margin < 0:
            fund_risk += 10
            risk_factors.append("Negative profitability")
        if fundamentals.revenue_growth > 20:
            fund_risk -= 10
            mitigating_factors.append("Strong revenue growth")
        risk.fundamental_risk = min(max(fund_risk, 0), 100)
        
        # Sentiment Risk
        avg_positive = np.mean([s.positive_ratio for s in sentiment]) if sentiment else 0.5
        if avg_positive < 0.3:
            risk.sentiment_risk = 75
            risk_factors.append("Negative social sentiment")
        elif avg_positive > 0.7:
            risk.sentiment_risk = 30
            mitigating_factors.append("Positive sentiment momentum")
        else:
            risk.sentiment_risk = 50
            
        # Overall Risk Score
        risk.risk_score = np.mean([
            risk.volatility_risk,
            risk.market_risk,
            risk.liquidity_risk,
            risk.fundamental_risk,
            risk.sentiment_risk
        ])
        
        # Risk Level
        if risk.risk_score >= 70:
            risk.overall_risk = RiskLevel.VERY_HIGH
        elif risk.risk_score >= 55:
            risk.overall_risk = RiskLevel.HIGH
        elif risk.risk_score >= 40:
            risk.overall_risk = RiskLevel.MODERATE
        else:
            risk.overall_risk = RiskLevel.LOW
            
        risk.risk_factors = risk_factors
        risk.mitigating_factors = mitigating_factors
        
        # Price Targets (scenario analysis)
        if technicals.current_price > 0:
            risk.base_case_target = technicals.current_price * 1.1
            risk.bull_case_target = technicals.current_price * 1.25
            risk.bear_case_target = technicals.current_price * 0.85
            
        return risk


# =============================================================================
# MAIN ANALYZER
# =============================================================================

class TrendAnalyzerPro:
    """Main trend-to-stock analysis engine"""
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or Config.DB_PATH
        self._setup_logging()
        self._setup_database()
        self._load_mappings()
        
        # Initialize components
        self.technical_analyzer = TechnicalAnalyzer()
        self.fundamental_analyzer = FundamentalAnalyzer()
        self.risk_assessor = RiskAssessor()
        
        # Initialize AI providers
        self.perplexity = PerplexityResearch() if Config.PERPLEXITY_API_KEY else None
        self.openai = OpenAIResearch() if Config.OPENAI_API_KEY else None
        self.anthropic = AnthropicResearch() if Config.ANTHROPIC_API_KEY else None
        
        # Initialize social providers
        self.twitter = TwitterSentiment()
        self.reddit = RedditSentiment()
        self.stocktwits = StockTwitsSentiment()
        
        self.logger.info("TrendAnalyzerPro initialized")
        self._log_available_services()
        
    def _setup_logging(self):
        """Configure logging"""
        os.makedirs('logs', exist_ok=True)
        os.makedirs('data', exist_ok=True)
        os.makedirs('reports', exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('logs/analyzer_pro.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def _log_available_services(self):
        """Log which services are available"""
        services = Config.validate()
        self.logger.info("Available services:")
        for service, available in services.items():
            status = "✅" if available else "❌"
            self.logger.info(f"  {status} {service}")
            
    def _setup_database(self):
        """Initialize database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS companies (
                ticker TEXT PRIMARY KEY,
                company_name TEXT,
                sector TEXT,
                industry TEXT,
                market_cap REAL,
                description TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS product_mappings (
                product_term TEXT,
                ticker TEXT,
                confidence REAL,
                mapping_type TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trend TEXT,
                ticker TEXT,
                analysis_json TEXT,
                timestamp TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS api_usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider TEXT,
                calls_today INTEGER DEFAULT 0,
                date TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
        
    def _load_mappings(self):
        """Load company and product mappings"""
        # Companies (expanded list)
        companies = [
            # Mega Cap
            ("AAPL", "Apple Inc.", "Technology", "Consumer Electronics", 3000, "iPhone, iPad, Mac, Vision Pro"),
            ("MSFT", "Microsoft Corporation", "Technology", "Software", 3100, "Windows, Azure, Copilot, Xbox"),
            ("GOOGL", "Alphabet Inc.", "Communication Services", "Internet", 1900, "Google, YouTube, Android, Gemini"),
            ("AMZN", "Amazon.com Inc.", "Consumer Cyclical", "E-commerce", 1900, "AWS, Prime, Alexa"),
            ("NVDA", "NVIDIA Corporation", "Technology", "Semiconductors", 3200, "GPUs, AI chips, CUDA"),
            ("META", "Meta Platforms Inc.", "Communication Services", "Social Media", 1400, "Facebook, Instagram, WhatsApp"),
            ("TSLA", "Tesla Inc.", "Consumer Cyclical", "Auto", 800, "EVs, FSD, Cybertruck"),
            
            # Large Cap Tech
            ("NFLX", "Netflix Inc.", "Communication Services", "Streaming", 300, "Streaming"),
            ("CRM", "Salesforce Inc.", "Technology", "Software", 280, "CRM, Slack"),
            ("ADBE", "Adobe Inc.", "Technology", "Software", 240, "Creative Cloud, Firefly"),
            ("AMD", "Advanced Micro Devices", "Technology", "Semiconductors", 250, "CPUs, GPUs"),
            ("INTC", "Intel Corporation", "Technology", "Semiconductors", 180, "Processors"),
            
            # Gaming
            ("RBLX", "Roblox Corporation", "Communication Services", "Gaming", 35, "Gaming platform"),
            ("EA", "Electronic Arts Inc.", "Technology", "Gaming", 40, "EA Sports, Apex"),
            ("TTWO", "Take-Two Interactive", "Communication Services", "Gaming", 30, "GTA, NBA 2K"),
            
            # Social
            ("SNAP", "Snap Inc.", "Communication Services", "Social Media", 18, "Snapchat"),
            ("PINS", "Pinterest Inc.", "Communication Services", "Social Media", 25, "Pinterest"),
            ("RDDT", "Reddit Inc.", "Communication Services", "Social Media", 25, "Reddit"),
            
            # Fintech
            ("PYPL", "PayPal Holdings Inc.", "Financial Services", "Payments", 70, "PayPal, Venmo"),
            ("XYZ", "Block Inc.", "Technology", "Fintech", 45, "Square, Cash App"),
            ("COIN", "Coinbase Global Inc.", "Financial Services", "Crypto", 45, "Crypto exchange"),
            ("V", "Visa Inc.", "Financial Services", "Payments", 550, "Payments"),
            ("MA", "Mastercard Inc.", "Financial Services", "Payments", 420, "Payments"),
            
            # Healthcare
            ("LLY", "Eli Lilly and Company", "Healthcare", "Pharma", 750, "Mounjaro, Zepbound"),
            ("NVO", "Novo Nordisk A/S", "Healthcare", "Pharma", 550, "Ozempic, Wegovy"),
            ("PFE", "Pfizer Inc.", "Healthcare", "Pharma", 160, "Vaccines, drugs"),
            ("MRNA", "Moderna Inc.", "Healthcare", "Biotech", 45, "mRNA vaccines"),
            
            # E-commerce/Retail
            ("SHOP", "Shopify Inc.", "Technology", "E-commerce", 100, "E-commerce platform"),
            ("WMT", "Walmart Inc.", "Consumer Defensive", "Retail", 550, "Retail"),
            ("COST", "Costco Wholesale Corp", "Consumer Defensive", "Retail", 350, "Warehouse retail"),
            
            # Transportation
            ("UBER", "Uber Technologies Inc.", "Technology", "Mobility", 150, "Rideshare, Uber Eats"),
            ("ABNB", "Airbnb Inc.", "Consumer Cyclical", "Travel", 95, "Short-term rentals"),
            ("DASH", "DoorDash Inc.", "Technology", "Delivery", 55, "Food delivery"),
            
            # Cloud/Enterprise
            ("SNOW", "Snowflake Inc.", "Technology", "Cloud", 65, "Data cloud"),
            ("PLTR", "Palantir Technologies", "Technology", "Software", 55, "Data analytics, AI"),
            ("CRWD", "CrowdStrike Holdings", "Technology", "Cybersecurity", 75, "Endpoint security"),
            ("ZM", "Zoom Video Communications", "Technology", "Software", 22, "Video conferencing"),
        ]
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for ticker, name, sector, industry, mcap, desc in companies:
            cursor.execute('''
                INSERT OR REPLACE INTO companies VALUES (?, ?, ?, ?, ?, ?)
            ''', (ticker, name, sector, industry, mcap, desc))
            
        # Product mappings
        products = [
            ("iPhone", "AAPL", 0.95), ("iPad", "AAPL", 0.90), ("MacBook", "AAPL", 0.90),
            ("Vision Pro", "AAPL", 0.95), ("AirPods", "AAPL", 0.85),
            ("GeForce", "NVDA", 0.90), ("RTX", "NVDA", 0.88), ("H100", "NVDA", 0.95),
            ("CUDA", "NVDA", 0.80), ("Blackwell", "NVDA", 0.92),
            ("Tesla", "TSLA", 0.98), ("Cybertruck", "TSLA", 0.95), ("FSD", "TSLA", 0.85),
            ("Model 3", "TSLA", 0.90), ("Model Y", "TSLA", 0.90),
            ("ChatGPT", "MSFT", 0.75), ("Copilot", "MSFT", 0.85), ("Azure", "MSFT", 0.80),
            ("Xbox", "MSFT", 0.85), ("Windows", "MSFT", 0.80),
            ("YouTube", "GOOGL", 0.90), ("Gemini", "GOOGL", 0.85), ("Android", "GOOGL", 0.85),
            ("Instagram", "META", 0.90), ("WhatsApp", "META", 0.85), ("Threads", "META", 0.85),
            ("Ozempic", "NVO", 0.95), ("Wegovy", "NVO", 0.95), ("GLP-1", "NVO", 0.85),
            ("Mounjaro", "LLY", 0.95), ("Zepbound", "LLY", 0.95),
            ("GTA 6", "TTWO", 0.95), ("GTA", "TTWO", 0.90),
            ("Netflix", "NFLX", 0.95), ("Roblox", "RBLX", 0.95),
            ("Uber", "UBER", 0.95), ("Uber Eats", "UBER", 0.88),
            ("bitcoin", "COIN", 0.80), ("crypto", "COIN", 0.75),
            ("Venmo", "PYPL", 0.88), ("Cash App", "XYZ", 0.90),
        ]
        
        for product, ticker, conf in products:
            cursor.execute('''
                INSERT OR REPLACE INTO product_mappings VALUES (?, ?, ?, 'product')
            ''', (product, ticker, conf))
            
        conn.commit()
        conn.close()
        self.logger.info(f"Loaded {len(companies)} companies, {len(products)} product mappings")
        
        # Industry keywords
        self.industry_keywords = {
            'artificial intelligence': ['NVDA', 'GOOGL', 'MSFT', 'META', 'PLTR'],
            'AI': ['NVDA', 'GOOGL', 'MSFT', 'META', 'PLTR'],
            'machine learning': ['NVDA', 'GOOGL', 'MSFT'],
            'electric vehicle': ['TSLA', 'RIVN', 'LCID', 'F', 'GM'],
            'EV': ['TSLA', 'RIVN', 'F', 'GM'],
            'streaming': ['NFLX', 'DIS', 'AMZN'],
            'social media': ['META', 'SNAP', 'PINS', 'RDDT'],
            'gaming': ['RBLX', 'EA', 'TTWO', 'MSFT', 'NVDA'],
            'cryptocurrency': ['COIN', 'XYZ'],
            'weight loss': ['NVO', 'LLY'],
            'GLP-1': ['NVO', 'LLY'],
            'cloud': ['AMZN', 'MSFT', 'GOOGL', 'SNOW'],
            'cybersecurity': ['CRWD', 'ZS'],
            'fintech': ['PYPL', 'XYZ', 'COIN'],
            'e-commerce': ['AMZN', 'SHOP', 'WMT'],
        }
        
    def analyze_trend(self, trend: str, deep_research: bool = True) -> TrendAnalysisReport:
        """
        Main analysis method - performs comprehensive trend-to-stock analysis
        
        Args:
            trend: The trend/topic to analyze
            deep_research: Whether to use AI research APIs (costs money)
            
        Returns:
            Complete TrendAnalysisReport
        """
        self.logger.info(f"Starting analysis: {trend}")
        start_time = time.time()
        
        report = TrendAnalysisReport(
            trend=trend,
            analysis_timestamp=datetime.now().isoformat()
        )
        
        # Step 1: Trend Research (AI-powered)
        if deep_research and self.perplexity:
            self.logger.info("Conducting Perplexity research...")
            trend_insight = self.perplexity.research(
                f"Market analysis: {trend}. Recent news, market impact, affected companies, investment implications."
            )
            report.trend_research.append(trend_insight)
            
        # Step 2: Find relevant companies
        self.logger.info("Mapping to companies...")
        mapped_tickers = self._find_relevant_companies(trend)
        
        # Step 3: Deep analysis on each company
        for ticker, relevance, mapping_type in mapped_tickers[:Config.MAX_COMPANIES_PER_TREND]:
            self.logger.info(f"Analyzing {ticker}...")
            
            company_analysis = self._analyze_company(
                ticker, trend, relevance, mapping_type, deep_research
            )
            
            if company_analysis:
                report.mapped_companies.append(company_analysis)
                
        # Step 4: Generate executive summary
        report.executive_summary = self._generate_executive_summary(report)
        report.key_findings = self._extract_key_findings(report)
        report.investment_implications = self._extract_implications(report)
        
        # Step 5: Generate recommendations
        report.top_picks = [
            c.ticker for c in report.mapped_companies 
            if c.signal in [SignalStrength.STRONG_BUY, SignalStrength.BUY]
        ][:3]
        
        report.avoid_list = [
            c.ticker for c in report.mapped_companies
            if c.signal in [SignalStrength.STRONG_SELL, SignalStrength.SELL]
        ][:3]
        
        # Save to database
        self._save_analysis(report)
        
        elapsed = time.time() - start_time
        self.logger.info(f"Analysis complete in {elapsed:.1f}s. {len(report.mapped_companies)} companies analyzed.")
        
        return report
        
    def _find_relevant_companies(self, trend: str) -> List[Tuple[str, float, str]]:
        """Find companies relevant to the trend"""
        matches = []
        trend_lower = trend.lower()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Direct company mentions
        cursor.execute('SELECT ticker, company_name FROM companies')
        for ticker, name in cursor.fetchall():
            if ticker.lower() in trend_lower or name.lower() in trend_lower:
                matches.append((ticker, 0.95, "direct_mention"))
                
        # Product mappings
        cursor.execute('SELECT product_term, ticker, confidence FROM product_mappings')
        for product, ticker, conf in cursor.fetchall():
            if product.lower() in trend_lower:
                matches.append((ticker, conf, "product_mapping"))
                
        conn.close()
        
        # Industry keywords
        for keyword, tickers in self.industry_keywords.items():
            if keyword in trend_lower:
                for ticker in tickers:
                    matches.append((ticker, 0.70, "industry_keyword"))
                    
        # Deduplicate keeping highest confidence
        seen = {}
        for ticker, conf, mtype in matches:
            if ticker not in seen or conf > seen[ticker][0]:
                seen[ticker] = (conf, mtype)
                
        return [(t, c, m) for t, (c, m) in sorted(seen.items(), key=lambda x: -x[1][0])]
        
    def _analyze_company(self, ticker: str, trend: str, relevance: float, 
                         mapping_type: str, deep_research: bool) -> Optional[CompanyAnalysis]:
        """Perform comprehensive company analysis"""
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM companies WHERE ticker = ?', (ticker,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
            
        analysis = CompanyAnalysis(
            ticker=ticker,
            company_name=row[1],
            sector=row[2],
            industry=row[3],
            trend_relevance=relevance,
            mapping_type=mapping_type
        )
        
        # Technical Analysis
        analysis.technicals = self.technical_analyzer.analyze(ticker)
        
        # Fundamental Analysis
        analysis.fundamentals = self.fundamental_analyzer.analyze(ticker)
        
        # Social Sentiment
        analysis.social_sentiment = [
            self.reddit.get_sentiment(trend, ticker),
            self.stocktwits.get_sentiment(trend, ticker)
        ]
        
        if Config.TWITTER_BEARER_TOKEN:
            analysis.social_sentiment.append(
                self.twitter.get_sentiment(trend, ticker)
            )
            
        # AI Research (if enabled)
        if deep_research and self.perplexity:
            insight = self.perplexity.analyze_trend_impact(trend, ticker, row[1])
            analysis.ai_insights.append(insight)
            
        # Risk Assessment
        analysis.risk_assessment = self.risk_assessor.assess(
            analysis.technicals,
            analysis.fundamentals,
            analysis.social_sentiment
        )
        
        # Generate Investment Thesis
        if deep_research and self.perplexity:
            thesis_data = {
                'ticker': ticker,
                'company_name': row[1],
                'sector': row[2],
                'trend': trend,
                'technical_signal': analysis.technicals.overall_technical_signal,
                'sentiment': self._aggregate_sentiment(analysis.social_sentiment),
                'risk_level': analysis.risk_assessment.overall_risk.value,
                'price_change_1m': analysis.technicals.price_change_1m,
                'rsi': analysis.technicals.rsi_14,
                'volume_ratio': analysis.technicals.volume_ratio
            }
            analysis.investment_thesis = self.perplexity.generate_investment_thesis(thesis_data)
            
        # Determine Signal
        analysis.signal = self._determine_signal(analysis)
        analysis.confidence_score = self._calculate_confidence(analysis)
        
        return analysis
        
    def _aggregate_sentiment(self, sentiments: List[SocialSentiment]) -> str:
        """Aggregate sentiment across sources"""
        if not sentiments:
            return "neutral"
            
        avg_positive = np.mean([s.positive_ratio for s in sentiments])
        
        if avg_positive > 0.6:
            return "positive"
        elif avg_positive < 0.4:
            return "negative"
        return "neutral"
        
    def _determine_signal(self, analysis: CompanyAnalysis) -> SignalStrength:
        """Determine investment signal"""
        score = 0
        
        # Technical (40%)
        tech_signal = analysis.technicals.overall_technical_signal
        if tech_signal == "Bullish":
            score += 40
        elif tech_signal == "Bearish":
            score -= 40
            
        # Sentiment (30%)
        sentiment = self._aggregate_sentiment(analysis.social_sentiment)
        if sentiment == "positive":
            score += 30
        elif sentiment == "negative":
            score -= 30
            
        # Risk (20%)
        risk = analysis.risk_assessment.overall_risk
        if risk == RiskLevel.LOW:
            score += 20
        elif risk == RiskLevel.VERY_HIGH:
            score -= 20
            
        # Trend Relevance (10%)
        score += int(analysis.trend_relevance * 10)
        
        if score >= 60:
            return SignalStrength.STRONG_BUY
        elif score >= 30:
            return SignalStrength.BUY
        elif score <= -60:
            return SignalStrength.STRONG_SELL
        elif score <= -30:
            return SignalStrength.SELL
        return SignalStrength.HOLD
        
    def _calculate_confidence(self, analysis: CompanyAnalysis) -> float:
        """Calculate confidence in the analysis"""
        factors = []
        
        # Data availability
        if analysis.technicals.current_price > 0:
            factors.append(0.9)
        if analysis.fundamentals.market_cap > 0:
            factors.append(0.85)
        if analysis.social_sentiment:
            factors.append(0.8)
        if analysis.ai_insights:
            factors.append(0.9)
            
        # Trend relevance
        factors.append(analysis.trend_relevance)
        
        return np.mean(factors) if factors else 0.5
        
    def _generate_executive_summary(self, report: TrendAnalysisReport) -> str:
        """Generate executive summary"""
        if not report.mapped_companies:
            return f"No significant company mappings found for trend: {report.trend}"
            
        top_companies = report.mapped_companies[:3]
        signals = [c.signal.value for c in top_companies]
        
        summary = f"""
EXECUTIVE SUMMARY: {report.trend}
Analysis Date: {report.analysis_timestamp[:10]}

This analysis identified {len(report.mapped_companies)} companies with exposure to "{report.trend}".

Top Opportunities:
"""
        for c in top_companies:
            summary += f"- {c.ticker} ({c.company_name}): {c.signal.value}, Confidence: {c.confidence_score:.0%}\n"
            
        if report.trend_research:
            summary += f"\nKey Research Insight:\n{report.trend_research[0].summary[:300]}..."
            
        return summary.strip()
        
    def _extract_key_findings(self, report: TrendAnalysisReport) -> List[str]:
        """Extract key findings"""
        findings = []
        
        if report.mapped_companies:
            # Signal distribution
            buy_count = sum(1 for c in report.mapped_companies if c.signal in [SignalStrength.BUY, SignalStrength.STRONG_BUY])
            sell_count = sum(1 for c in report.mapped_companies if c.signal in [SignalStrength.SELL, SignalStrength.STRONG_SELL])
            
            findings.append(f"{buy_count} companies show bullish signals, {sell_count} show bearish signals")
            
            # Top performer
            top = report.mapped_companies[0]
            findings.append(f"Highest relevance: {top.ticker} ({top.trend_relevance:.0%} match)")
            
            # Technical consensus
            bullish_tech = sum(1 for c in report.mapped_companies if c.technicals.overall_technical_signal == "Bullish")
            findings.append(f"{bullish_tech}/{len(report.mapped_companies)} companies technically bullish")
            
        return findings
        
    def _extract_implications(self, report: TrendAnalysisReport) -> List[str]:
        """Extract investment implications"""
        implications = []
        
        if report.top_picks:
            implications.append(f"Consider positions in: {', '.join(report.top_picks)}")
            
        if report.avoid_list:
            implications.append(f"Exercise caution with: {', '.join(report.avoid_list)}")
            
        # Risk-adjusted recommendation
        low_risk = [c for c in report.mapped_companies if c.risk_assessment.overall_risk == RiskLevel.LOW]
        if low_risk:
            implications.append(f"Low-risk options: {', '.join(c.ticker for c in low_risk[:3])}")
            
        return implications
        
    def _save_analysis(self, report: TrendAnalysisReport):
        """Save analysis to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for company in report.mapped_companies:
            cursor.execute('''
                INSERT INTO analysis_history (trend, ticker, analysis_json, timestamp)
                VALUES (?, ?, ?, ?)
            ''', (
                report.trend,
                company.ticker,
                json.dumps(asdict(company), default=str),
                report.analysis_timestamp
            ))
            
        conn.commit()
        conn.close()
        
    def print_report(self, report: TrendAnalysisReport):
        """Print formatted report to console"""
        print("\n" + "="*80)
        print(f"📊 TREND ANALYSIS REPORT: {report.trend}")
        print("="*80)
        print(f"Generated: {report.analysis_timestamp}")
        print()
        
        print("📋 EXECUTIVE SUMMARY")
        print("-"*40)
        print(report.executive_summary)
        print()
        
        print("🔑 KEY FINDINGS")
        print("-"*40)
        for finding in report.key_findings:
            print(f"  • {finding}")
        print()
        
        print("💼 COMPANY ANALYSIS")
        print("-"*40)
        
        for i, company in enumerate(report.mapped_companies[:5], 1):
            signal_emoji = {
                SignalStrength.STRONG_BUY: "🟢🟢",
                SignalStrength.BUY: "🟢",
                SignalStrength.HOLD: "🟡",
                SignalStrength.SELL: "🔴",
                SignalStrength.STRONG_SELL: "🔴🔴"
            }
            
            print(f"\n{i}. {company.ticker} - {company.company_name}")
            print(f"   Signal: {signal_emoji.get(company.signal, '')} {company.signal.value}")
            print(f"   Confidence: {company.confidence_score:.0%}")
            print(f"   Relevance: {company.trend_relevance:.0%} ({company.mapping_type})")
            
            tech = company.technicals
            if tech.current_price > 0:
                print(f"   Price: ${tech.current_price:.2f} ({tech.price_change_1m:+.1f}% 1M)")
                print(f"   RSI: {tech.rsi_14:.1f} | MACD: {tech.macd_signal_str}")
                print(f"   Technical: {tech.overall_technical_signal}")
                
            risk = company.risk_assessment
            print(f"   Risk: {risk.overall_risk.value} (Score: {risk.risk_score:.0f}/100)")
            
            if company.investment_thesis:
                print(f"   Thesis: {company.investment_thesis[:200]}...")
                
        print()
        print("📈 RECOMMENDATIONS")
        print("-"*40)
        for impl in report.investment_implications:
            print(f"  → {impl}")
            
        print()
        print("="*80)


# =============================================================================
# COMMAND LINE INTERFACE
# =============================================================================

def main():
    """Main entry point"""
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    TREND-TO-STOCK ANALYZER PRO v3.0                          ║
║                 Investment Banking Grade Analysis                             ║
║                                                                              ║
║  Features: Perplexity Pro | Multi-LLM | Social Sentiment | Technical Analysis ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """)
    
    # Check configuration
    services = Config.validate()
    print("Service Status:")
    for service, available in services.items():
        status = "✅ Connected" if available else "❌ Not configured"
        print(f"  {service.title()}: {status}")
    print()
    
    # Initialize analyzer
    analyzer = TrendAnalyzerPro()
    
    # Example analysis
    trends_to_analyze = [
        "NVIDIA AI chips demand",
        # "Ozempic weight loss drug",
        # "Apple Vision Pro launch",
    ]
    
    for trend in trends_to_analyze:
        print(f"\n🔍 Analyzing: {trend}")
        print("-" * 50)
        
        # Set deep_research=True if you have API keys configured
        report = analyzer.analyze_trend(trend, deep_research=bool(Config.PERPLEXITY_API_KEY))
        analyzer.print_report(report)
        

if __name__ == "__main__":
    main()
