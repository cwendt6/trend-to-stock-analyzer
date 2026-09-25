import pandas as pd
import numpy as np
import re
import sqlite3
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import yfinance as yf
from fuzzywuzzy import fuzz, process
import requests
import json
import time
from pytrends.request import TrendReq
import feedparser
import os
import statistics
from collections import Counter
import random
import logging

@dataclass
class CompanyMapping:
    ticker: str
    company_name: str
    confidence_score: float
    mapping_type: str
    sector: str
    market_cap: float
    relevance_score: float

@dataclass
class TrendAnalysis:
    trend: str
    search_volume: int
    growth_rate: float
    trend_type: str
    mapped_companies: List[CompanyMapping]
    total_confidence: float
    news_sentiment: str = "neutral"
    trend_momentum: str = "stable"
    historical_avg: int = 0

class FreeTrendMapper:
    def __init__(self, db_path: str = "free_trend_mapping.db"):
        self.db_path = db_path
        self.setup_database()
        self.load_company_data()
        self.setup_mapping_rules()
        self.pytrends = TrendReq(hl='en-US', tz=360)
        self.setup_logging()
        
    def setup_logging(self):
        """Setup logging configuration to overwrite the log file each run"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
            logging.FileHandler('trend_mapper.log', mode='w'),  # Overwrite log each run
            logging.StreamHandler()  # Also print to console
        ]
    )
        
    def setup_database(self):
        """Initialize SQLite database with mapping tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Company master table - expanded free S&P 500 + popular stocks
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS companies (
                ticker TEXT PRIMARY KEY,
                company_name TEXT,
                sector TEXT,
                industry TEXT,
                market_cap REAL,
                description TEXT,
                exchange TEXT,
                country TEXT,
                added_date TEXT
            )
        ''')
        
        # Product-to-company mappings
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS product_mappings (
                id INTEGER PRIMARY KEY,
                product_term TEXT,
                ticker TEXT,
                confidence REAL,
                mapping_type TEXT,
                created_date TEXT,
                FOREIGN KEY (ticker) REFERENCES companies (ticker)
            )
        ''')
        
        # Historical trend mappings with enhanced tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trend_history (
                id INTEGER PRIMARY KEY,
                trend TEXT,
                ticker TEXT,
                confidence REAL,
                date_mapped TEXT,
                stock_price REAL,
                volume REAL,
                search_volume INTEGER,
                sentiment_score REAL
            )
        ''')
        
        # Free news cache with enhanced sentiment tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS news_cache (
                id INTEGER PRIMARY KEY,
                keyword TEXT,
                title TEXT,
                summary TEXT,
                url TEXT,
                published_date TEXT,
                sentiment_score REAL,
                source TEXT,
                relevance_score REAL
            )
        ''')
        
        # Trend performance tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trend_performance (
                id INTEGER PRIMARY KEY,
                trend TEXT,
                ticker TEXT,
                analysis_date TEXT,
                stock_price_before REAL,
                stock_price_after REAL,
                days_tracked INTEGER,
                performance_pct REAL
            )
        ''')
        
        conn.commit()
        conn.close()
        
    def load_company_data(self):
        """Load expanded company data using free sources"""
        # Significantly expanded free company database
        free_companies = [
            # Mega Cap Tech
            ("AAPL", "Apple Inc.", "Technology", "Consumer Electronics", 3000000, "iPhone, iPad, Mac, Services, App Store, AirPods, Apple Watch", "NASDAQ", "US"),
            ("MSFT", "Microsoft Corporation", "Technology", "Software", 2800000, "Windows, Office, Azure, Xbox, LinkedIn, Teams, Surface", "NASDAQ", "US"),
            ("GOOGL", "Alphabet Inc.", "Communication Services", "Internet Content", 1700000, "Search, advertising, YouTube, Android, cloud, Pixel, Nest", "NASDAQ", "US"),
            ("AMZN", "Amazon.com Inc.", "Consumer Cyclical", "Internet Retail", 1500000, "E-commerce, AWS, Prime, Alexa, Fire TV, Kindle, Whole Foods", "NASDAQ", "US"),
            ("META", "Meta Platforms Inc.", "Communication Services", "Social Media", 800000, "Facebook, Instagram, WhatsApp, VR, metaverse, Oculus, Threads", "NASDAQ", "US"),
            ("TSLA", "Tesla Inc.", "Consumer Cyclical", "Auto Manufacturers", 800000, "Electric vehicles, energy storage, solar, autopilot, Superchargers", "NASDAQ", "US"),
            ("NVDA", "NVIDIA Corporation", "Technology", "Semiconductors", 2000000, "Graphics cards, AI chips, data center, gaming, autonomous vehicles", "NASDAQ", "US"),
            
            # Large Cap Tech
            ("NFLX", "Netflix Inc.", "Communication Services", "Entertainment", 200000, "Streaming video content, original series, movies, documentaries", "NASDAQ", "US"),
            ("CRM", "Salesforce Inc.", "Technology", "Software", 200000, "CRM software, cloud services, business automation, Slack", "NYSE", "US"),
            ("ADBE", "Adobe Inc.", "Technology", "Software", 220000, "Creative software, Photoshop, Illustrator, PDF, Creative Cloud", "NASDAQ", "US"),
            ("ORCL", "Oracle Corporation", "Technology", "Software", 300000, "Database software, cloud applications, enterprise software", "NYSE", "US"),
            ("INTC", "Intel Corporation", "Technology", "Semiconductors", 150000, "Processors, chips, data center, PC components, semiconductors", "NASDAQ", "US"),
            ("AMD", "Advanced Micro Devices", "Technology", "Semiconductors", 200000, "Processors, graphics cards, data center chips, gaming", "NASDAQ", "US"),
            ("QCOM", "QUALCOMM Inc.", "Technology", "Semiconductors", 180000, "Mobile chips, 5G technology, wireless communications", "NASDAQ", "US"),
            
            # Streaming & Entertainment
            ("DIS", "The Walt Disney Company", "Communication Services", "Entertainment", 180000, "Movies, theme parks, Disney+, streaming, ESPN, Marvel, Star Wars", "NYSE", "US"),
            ("RBLX", "Roblox Corporation", "Communication Services", "Gaming", 25000, "Gaming platform, virtual worlds, metaverse, user-generated content", "NYSE", "US"),
            ("EA", "Electronic Arts Inc.", "Technology", "Gaming", 35000, "Video games, FIFA, Madden, Apex Legends, Battlefield", "NASDAQ", "US"),
            ("TTWO", "Take-Two Interactive", "Communication Services", "Gaming", 25000, "Video games, Grand Theft Auto, NBA 2K, Red Dead Redemption", "NASDAQ", "US"),
            ("ATVI", "Activision Blizzard", "Communication Services", "Gaming", 60000, "Call of Duty, World of Warcraft, Candy Crush, Overwatch", "NASDAQ", "US"),
            
            # Social & Communication
            ("SNAP", "Snap Inc.", "Communication Services", "Internet Content", 15000, "Snapchat, AR filters, social media, advertising, Spectacles", "NYSE", "US"),
            ("PINS", "Pinterest Inc.", "Communication Services", "Internet Content", 20000, "Visual discovery, social media, shopping, inspiration", "NYSE", "US"),
            ("TWTR", "Twitter Inc.", "Communication Services", "Internet Content", 40000, "Social media, microblogging, news, advertising, X", "NYSE", "US"),
            ("MTCH", "Match Group Inc.", "Communication Services", "Internet Content", 25000, "Dating apps, Tinder, Hinge, Match.com, online dating", "NASDAQ", "US"),
            ("RDDT", "Reddit Inc.", "Communication Services", "Internet Content", 12000, "Social media platform, communities, discussions, memes", "NYSE", "US"),
            
            # E-commerce & Retail
            ("SHOP", "Shopify Inc.", "Technology", "E-commerce", 80000, "E-commerce platform, online stores, merchant services, payments", "NYSE", "US"),
            ("EBAY", "eBay Inc.", "Consumer Cyclical", "Internet Retail", 30000, "Online marketplace, auctions, e-commerce, PayPal spinoff", "NASDAQ", "US"),
            ("ETSY", "Etsy Inc.", "Consumer Cyclical", "Internet Retail", 8000, "Handmade marketplace, crafts, vintage, creative products", "NASDAQ", "US"),
            ("WMT", "Walmart Inc.", "Consumer Defensive", "Discount Stores", 500000, "Retail, grocery, e-commerce, Sam's Club, supercenters", "NYSE", "US"),
            ("TGT", "Target Corporation", "Consumer Cyclical", "Discount Stores", 70000, "Retail, grocery, home goods, clothing, online shopping", "NYSE", "US"),
            ("COST", "Costco Wholesale Corp", "Consumer Defensive", "Discount Stores", 250000, "Warehouse retail, bulk shopping, membership, Kirkland", "NASDAQ", "US"),
            ("HD", "The Home Depot Inc.", "Consumer Cyclical", "Home Improvement", 350000, "Home improvement, tools, construction supplies, DIY", "NYSE", "US"),
            ("LOW", "Lowe's Companies Inc.", "Consumer Cyclical", "Home Improvement", 120000, "Home improvement, appliances, tools, garden center", "NYSE", "US"),
            
            # Fitness & Apparel
            ("LULU", "Lululemon Athletica", "Consumer Cyclical", "Apparel", 50000, "Athletic apparel, yoga wear, leggings, activewear, wellness", "NASDAQ", "US"),
            ("NKE", "Nike Inc.", "Consumer Cyclical", "Footwear", 200000, "Athletic footwear, apparel, Jordan brand, sportswear, SNKRS", "NYSE", "US"),
            ("ADDYY", "Adidas AG", "Consumer Cyclical", "Footwear", 40000, "Athletic footwear, sportswear, Yeezy, football, running", "OTC", "DE"),
            ("UAA", "Under Armour Inc.", "Consumer Cyclical", "Apparel", 8000, "Athletic apparel, footwear, fitness technology", "NYSE", "US"),
            ("PTON", "Peloton Interactive", "Consumer Cyclical", "Leisure", 3000, "Exercise bikes, fitness classes, home gym, subscriptions", "NASDAQ", "US"),
            
            # Automotive
            ("F", "Ford Motor Company", "Consumer Cyclical", "Auto Manufacturers", 50000, "Automobiles, trucks, electric vehicles, F-150, Mustang", "NYSE", "US"),
            ("GM", "General Motors Company", "Consumer Cyclical", "Auto Manufacturers", 60000, "Automobiles, electric vehicles, Chevrolet, Cadillac, trucks", "NYSE", "US"),
            ("RIVN", "Rivian Automotive", "Consumer Cyclical", "Auto Manufacturers", 15000, "Electric vehicles, pickup trucks, delivery vans, Amazon partnership", "NASDAQ", "US"),
            ("LCID", "Lucid Group Inc.", "Consumer Cyclical", "Auto Manufacturers", 8000, "Electric luxury vehicles, Air sedan, battery technology", "NASDAQ", "US"),
            
            # Financial Services
            ("JPM", "JPMorgan Chase & Co.", "Financial Services", "Banks", 450000, "Banking, investment, credit cards, mortgages, wealth management", "NYSE", "US"),
            ("BAC", "Bank of America Corp", "Financial Services", "Banks", 300000, "Banking, credit cards, mortgages, Merrill Lynch", "NYSE", "US"),
            ("WFC", "Wells Fargo & Company", "Financial Services", "Banks", 180000, "Banking, mortgages, credit cards, wealth management", "NYSE", "US"),
            ("V", "Visa Inc.", "Financial Services", "Credit Services", 500000, "Payment processing, credit cards, digital payments, global network", "NYSE", "US"),
            ("MA", "Mastercard Inc.", "Financial Services", "Credit Services", 400000, "Payment processing, credit cards, digital payments", "NYSE", "US"),
            ("PYPL", "PayPal Holdings Inc.", "Financial Services", "Credit Services", 80000, "Digital payments, Venmo, online transactions, Buy Now Pay Later", "NASDAQ", "US"),
            ("SQ", "Block Inc.", "Technology", "Software", 40000, "Payment processing, Square, Cash App, bitcoin, small business", "NYSE", "US"),
            ("COIN", "Coinbase Global Inc.", "Financial Services", "Capital Markets", 25000, "Cryptocurrency exchange, digital assets, bitcoin, trading", "NASDAQ", "US"),
            
            # Work & Communication Tools
            ("ZM", "Zoom Video Communications", "Technology", "Software", 30000, "Video conferencing, remote work, webinars, virtual events", "NASDAQ", "US"),
            ("DOCU", "DocuSign Inc.", "Technology", "Software", 12000, "Digital signatures, document management, electronic agreements", "NASDAQ", "US"),
            ("WORK", "Slack Technologies", "Technology", "Software", 25000, "Team communication, workplace collaboration, messaging", "NYSE", "US"),
            ("TEAM", "Atlassian Corporation", "Technology", "Software", 50000, "Software development tools, Jira, Confluence, team collaboration", "NASDAQ", "US"),
            
            # Cloud & Enterprise
            ("SNOW", "Snowflake Inc.", "Technology", "Software", 60000, "Cloud data platform, data warehousing, analytics", "NYSE", "US"),
            ("PLTR", "Palantir Technologies", "Technology", "Software", 35000, "Data analytics, big data, government contracts, AI", "NYSE", "US"),
            ("DDOG", "Datadog Inc.", "Technology", "Software", 35000, "Cloud monitoring, application performance, DevOps", "NASDAQ", "US"),
            ("OKTA", "Okta Inc.", "Technology", "Software", 15000, "Identity management, cybersecurity, single sign-on", "NASDAQ", "US"),
            
            # Food & Beverage
            ("SBUX", "Starbucks Corporation", "Consumer Cyclical", "Restaurants", 100000, "Coffee shops, beverages, food, mobile ordering, rewards", "NASDAQ", "US"),
            ("MCD", "McDonald's Corporation", "Consumer Cyclical", "Restaurants", 200000, "Fast food, restaurants, Big Mac, Happy Meal, global franchise", "NYSE", "US"),
            ("CMG", "Chipotle Mexican Grill", "Consumer Cyclical", "Restaurants", 60000, "Fast casual, Mexican food, burritos, digital ordering", "NYSE", "US"),
            ("YUM", "Yum! Brands Inc.", "Consumer Cyclical", "Restaurants", 35000, "Fast food, KFC, Taco Bell, Pizza Hut, franchise", "NYSE", "US"),
            ("BYND", "Beyond Meat Inc.", "Consumer Defensive", "Packaged Foods", 1000, "Plant-based meat, vegan protein, meat alternatives", "NASDAQ", "US"),
            
            # Healthcare & Biotech
            ("JNJ", "Johnson & Johnson", "Healthcare", "Drug Manufacturers", 400000, "Pharmaceuticals, medical devices, consumer products, vaccines", "NYSE", "US"),
            ("PFE", "Pfizer Inc.", "Healthcare", "Drug Manufacturers", 250000, "Pharmaceuticals, vaccines, COVID-19 vaccine, treatments", "NYSE", "US"),
            ("MRNA", "Moderna Inc.", "Healthcare", "Biotechnology", 50000, "mRNA vaccines, COVID-19 vaccine, biotechnology, therapeutics", "NASDAQ", "US"),
            ("TDOC", "Teladoc Health Inc.", "Healthcare", "Healthcare Information", 8000, "Telemedicine, virtual healthcare, remote consultations", "NYSE", "US"),
            
            # Transportation & Mobility
            ("UBER", "Uber Technologies Inc.", "Technology", "Software", 120000, "Ridesharing, food delivery, Uber Eats, mobility, freight", "NYSE", "US"),
            ("LYFT", "Lyft Inc.", "Technology", "Software", 15000, "Ridesharing, transportation, mobility, bike sharing", "NASDAQ", "US"),
            ("DASH", "DoorDash Inc.", "Technology", "Software", 60000, "Food delivery, restaurant delivery, gig economy", "NYSE", "US"),
            ("ABNB", "Airbnb Inc.", "Consumer Cyclical", "Travel Services", 80000, "Short-term rentals, vacation rentals, travel, experiences", "NASDAQ", "US"),
            
            # Energy & Renewables
            ("ENPH", "Enphase Energy Inc.", "Technology", "Solar", 25000, "Solar energy, microinverters, renewable energy systems", "NASDAQ", "US"),
            ("PLUG", "Plug Power Inc.", "Industrials", "Electrical Equipment", 8000, "Hydrogen fuel cells, clean energy, industrial applications", "NASDAQ", "US"),
            
            # Semiconductors & Hardware
            ("TSM", "Taiwan Semiconductor", "Technology", "Semiconductors", 500000, "Semiconductor manufacturing, chip production, Apple supplier", "NYSE", "TW"),
            ("AVGO", "Broadcom Inc.", "Technology", "Semiconductors", 600000, "Semiconductor solutions, wireless chips, enterprise software", "NASDAQ", "US"),
            ("MU", "Micron Technology Inc.", "Technology", "Semiconductors", 100000, "Memory chips, storage solutions, DRAM, NAND", "NASDAQ", "US"),
            
            # Cybersecurity
            ("CRWD", "CrowdStrike Holdings", "Technology", "Software", 50000, "Cybersecurity, endpoint protection, cloud security", "NASDAQ", "US"),
            ("ZS", "Zscaler Inc.", "Technology", "Software", 25000, "Cloud security, zero trust, internet security", "NASDAQ", "US"),
            
            # Real Estate & REITs
            ("AMT", "American Tower Corp", "Real Estate", "REIT", 100000, "Cell tower REIT, telecommunications infrastructure", "NYSE", "US"),
            ("PLD", "Prologis Inc.", "Real Estate", "REIT", 120000, "Industrial REIT, logistics real estate, warehouses", "NYSE", "US"),
            
            # Commodity & Materials
            ("GOLD", "Barrick Gold Corporation", "Basic Materials", "Gold", 35000, "Gold mining, precious metals, mining operations", "NYSE", "CA"),
            ("NEM", "Newmont Corporation", "Basic Materials", "Gold", 45000, "Gold mining, precious metals, sustainable mining", "NYSE", "US")
        ]
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for ticker, company_name, sector, industry, market_cap, description, exchange, country in free_companies:
            cursor.execute('''
                INSERT OR REPLACE INTO companies 
                (ticker, company_name, sector, industry, market_cap, description, exchange, country, added_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (ticker, company_name, sector, industry, market_cap, description, exchange, country, datetime.now().isoformat()))
        
        # Significantly expanded product mappings
        product_mappings = [
            # Apple ecosystem - expanded
            ("iPhone", "AAPL", 0.95, "direct_product"),
            ("iPhone 15", "AAPL", 0.98, "direct_product"),
            ("iPhone Pro", "AAPL", 0.95, "direct_product"),
            ("iPad", "AAPL", 0.90, "direct_product"),
            ("iPad Pro", "AAPL", 0.92, "direct_product"),
            ("MacBook", "AAPL", 0.90, "direct_product"),
            ("MacBook Pro", "AAPL", 0.92, "direct_product"),
            ("MacBook Air", "AAPL", 0.92, "direct_product"),
            ("Apple Watch", "AAPL", 0.90, "direct_product"),
            ("AirPods", "AAPL", 0.85, "direct_product"),
            ("AirPods Pro", "AAPL", 0.88, "direct_product"),
            ("App Store", "AAPL", 0.80, "service"),
            ("iOS", "AAPL", 0.75, "platform"),
            ("Mac Studio", "AAPL", 0.90, "direct_product"),
            ("Apple TV", "AAPL", 0.85, "direct_product"),
            ("Apple Vision Pro", "AAPL", 0.95, "direct_product"),
            ("Apple Pay", "AAPL", 0.80, "service"),
            ("iCloud", "AAPL", 0.75, "service"),
            ("Siri", "AAPL", 0.70, "technology"),
            
            # Tesla & EV - expanded
            ("Tesla", "TSLA", 0.98, "company_name"),
            ("Model 3", "TSLA", 0.90, "direct_product"),
            ("Model Y", "TSLA", 0.90, "direct_product"),
            ("Model S", "TSLA", 0.90, "direct_product"),
            ("Model X", "TSLA", 0.90, "direct_product"),
            ("Cybertruck", "TSLA", 0.95, "direct_product"),
            ("Tesla Semi", "TSLA", 0.92, "direct_product"),
            ("Supercharger", "TSLA", 0.85, "infrastructure"),
            ("autopilot", "TSLA", 0.80, "technology"),
            ("Full Self Driving", "TSLA", 0.85, "technology"),
            ("FSD", "TSLA", 0.85, "technology"),
            ("Powerwall", "TSLA", 0.80, "direct_product"),
            ("Solar Roof", "TSLA", 0.75, "direct_product"),
            ("electric vehicle", "TSLA", 0.70, "product_category"),
            ("electric car", "TSLA", 0.70, "product_category"),
            ("EV charging", "TSLA", 0.75, "service"),
            
            # Other EV manufacturers
            ("Ford Lightning", "F", 0.90, "direct_product"),
            ("F-150 Lightning", "F", 0.92, "direct_product"),
            ("Mustang Mach-E", "F", 0.88, "direct_product"),
            ("Chevrolet Bolt", "GM", 0.85, "direct_product"),
            ("Cadillac Lyriq", "GM", 0.88, "direct_product"),
            ("Rivian truck", "RIVN", 0.90, "direct_product"),
            ("Lucid Air", "LCID", 0.90, "direct_product"),
            
            # Fitness & Athletic Wear - expanded
            ("leggings", "LULU", 0.75, "product_category"),
            ("yoga pants", "LULU", 0.80, "product_category"),
            ("athletic wear", "LULU", 0.60, "product_category"),
            ("activewear", "LULU", 0.65, "product_category"),
            ("Lululemon", "LULU", 0.95, "company_name"),
            ("yoga wear", "LULU", 0.75, "product_category"),
            ("workout clothes", "LULU", 0.65, "product_category"),
            ("sneakers", "NKE", 0.85, "product_category"),
            ("running shoes", "NKE", 0.80, "product_category"),
            ("Jordan", "NKE", 0.90, "brand"),
            ("Air Jordan", "NKE", 0.95, "brand"),
            ("Nike Air", "NKE", 0.88, "brand"),
            ("Just Do It", "NKE", 0.75, "slogan"),
            ("swoosh", "NKE", 0.70, "brand"),
            ("exercise bike", "PTON", 0.85, "direct_product"),
            ("Peloton bike", "PTON", 0.95, "direct_product"),
            ("home fitness", "PTON", 0.75, "use_case"),
            ("spinning class", "PTON", 0.70, "use_case"),
            ("fitness subscription", "PTON", 0.75, "service"),
            
            # Social Media & Communication - expanded
            ("Facebook", "META", 0.95, "direct_product"),
            ("Instagram", "META", 0.90, "direct_product"),
            ("WhatsApp", "META", 0.85, "direct_product"),
            ("Threads", "META", 0.85, "direct_product"),
            ("metaverse", "META", 0.80, "technology"),
            ("VR headset", "META", 0.75, "technology"),
            ("Oculus", "META", 0.80, "brand"),
            ("Quest", "META", 0.80, "direct_product"),
            ("Reels", "META", 0.75, "feature"),
            ("Stories", "META", 0.70, "feature"),
            ("Snapchat", "SNAP", 0.95, "direct_product"),
            ("snap", "SNAP", 0.85, "action"),
            ("AR filters", "SNAP", 0.80, "feature"),
            ("Spectacles", "SNAP", 0.75, "direct_product"),
            ("Twitter", "TWTR", 0.95, "direct_product"),
            ("tweet", "TWTR", 0.85, "action"),
            ("X app", "TWTR", 0.90, "direct_product"),
            ("Pinterest", "PINS", 0.95, "direct_product"),
            ("pinning", "PINS", 0.80, "action"),
            ("mood board", "PINS", 0.70, "use_case"),
            
            # Streaming & Entertainment - expanded
            ("Netflix", "NFLX", 0.95, "company_name"),
            ("streaming", "NFLX", 0.70, "service_type"),
            ("binge watching", "NFLX", 0.60, "use_case"),
            ("Netflix original", "NFLX", 0.80, "content_type"),
            ("Disney+", "DIS", 0.90, "direct_product"),
            ("Disney Plus", "DIS", 0.90, "direct_product"),
            ("Marvel", "DIS", 0.75, "brand"),
            ("Star Wars", "DIS", 0.75, "brand"),
            ("Pixar", "DIS", 0.75, "brand"),
            ("Disney parks", "DIS", 0.80, "service"),
            ("Disneyland", "DIS", 0.85, "service"),
            ("Disney World", "DIS", 0.85, "service"),
            ("ESPN", "DIS", 0.75, "brand"),
            
            # Gaming - expanded
            ("Roblox", "RBLX", 0.95, "company_name"),
            ("gaming", "RBLX", 0.60, "industry"),
            ("metaverse game", "RBLX", 0.80, "product_category"),
            ("Xbox", "MSFT", 0.85, "direct_product"),
            ("Xbox Series X", "MSFT", 0.88, "direct_product"),
            ("Game Pass", "MSFT", 0.85, "service"),
            ("Halo", "MSFT", 0.75, "game_title"),
            ("FIFA", "EA", 0.90, "game_title"),
            ("Madden", "EA", 0.85, "game_title"),
            ("Apex Legends", "EA", 0.85, "game_title"),
            ("GTA", "TTWO", 0.90, "game_title"),
            ("NBA 2K", "TTWO", 0.85, "game_title"),
            ("Call of Duty", "ATVI", 0.90, "game_title"),
            ("World of Warcraft", "ATVI", 0.85, "game_title"),
            ("Candy Crush", "ATVI", 0.80, "game_title"),
            
            # Microsoft ecosystem - expanded
            ("Office 365", "MSFT", 0.80, "service"),
            ("Microsoft 365", "MSFT", 0.82, "service"),
            ("Teams", "MSFT", 0.75, "service"),
            ("Windows", "MSFT", 0.80, "platform"),
            ("Windows 11", "MSFT", 0.82, "platform"),
            ("Azure", "MSFT", 0.75, "service"),
            ("Surface", "MSFT", 0.80, "direct_product"),
            ("Outlook", "MSFT", 0.75, "service"),
            ("OneDrive", "MSFT", 0.70, "service"),
            ("PowerPoint", "MSFT", 0.75, "service"),
            ("Excel", "MSFT", 0.75, "service"),
            ("Word", "MSFT", 0.75, "service"),
            
            # AI & Semiconductors - expanded
            ("AI chips", "NVDA", 0.90, "direct_product"),
            ("graphics cards", "NVDA", 0.85, "direct_product"),
            ("GeForce", "NVDA", 0.85, "brand"),
            ("RTX", "NVDA", 0.85, "brand"),
            ("CUDA", "NVDA", 0.80, "technology"),
            ("artificial intelligence", "NVDA", 0.70, "technology"),
            ("machine learning", "NVDA", 0.65, "technology"),
            ("GPU", "NVDA", 0.80, "product_category"),
            ("data center", "NVDA", 0.75, "use_case"),
            ("gaming graphics", "NVDA", 0.80, "use_case"),
            ("Ryzen", "AMD", 0.85, "brand"),
            ("Radeon", "AMD", 0.80, "brand"),
            ("Intel Core", "INTC", 0.85, "brand"),
            ("Intel processor", "INTC", 0.80, "product_category"),
            
            # Payments & Fintech - expanded
            ("PayPal", "PYPL", 0.95, "company_name"),
            ("Venmo", "PYPL", 0.85, "direct_product"),
            ("Buy Now Pay Later", "PYPL", 0.75, "service"),
            ("BNPL", "PYPL", 0.75, "service"),
            ("Square", "SQ", 0.90, "brand"),
            ("Cash App", "SQ", 0.90, "direct_product"),
            ("Block", "SQ", 0.85, "company_name"),
            ("digital payments", "V", 0.70, "service_type"),
            ("credit cards", "V", 0.75, "product_category"),
            ("Visa card", "V", 0.85, "direct_product"),
            ("Mastercard", "MA", 0.90, "company_name"),
            ("contactless payment", "V", 0.70, "technology"),
            ("Coinbase", "COIN", 0.95, "company_name"),
            ("cryptocurrency", "COIN", 0.80, "product_category"),
            ("bitcoin trading", "COIN", 0.75, "service"),
            ("crypto exchange", "COIN", 0.85, "service"),
            
            # Work & Communication - expanded
            ("Zoom", "ZM", 0.95, "company_name"),
            ("video calls", "ZM", 0.75, "use_case"),
            ("remote work", "ZM", 0.65, "use_case"),
            ("video conference", "ZM", 0.80, "use_case"),
            ("webinar", "ZM", 0.75, "use_case"),
            ("Shopify", "SHOP", 0.95, "company_name"),
            ("e-commerce", "SHOP", 0.70, "industry"),
            ("online store", "SHOP", 0.70, "use_case"),
            ("e-commerce platform", "SHOP", 0.80, "service"),
            ("DocuSign", "DOCU", 0.95, "company_name"),
            ("digital signature", "DOCU", 0.85, "service"),
            ("electronic signature", "DOCU", 0.85, "service"),
            ("Slack", "WORK", 0.95, "company_name"),
            ("team chat", "WORK", 0.75, "use_case"),
            ("workplace messaging", "WORK", 0.75, "use_case"),
            
            # Cloud & Enterprise - expanded
            ("Salesforce", "CRM", 0.95, "company_name"),
            ("CRM software", "CRM", 0.85, "service"),
            ("customer relationship", "CRM", 0.70, "use_case"),
            ("Snowflake", "SNOW", 0.95, "company_name"),
            ("data warehouse", "SNOW", 0.80, "service"),
            ("cloud data", "SNOW", 0.75, "service"),
            ("Palantir", "PLTR", 0.95, "company_name"),
            ("big data", "PLTR", 0.75, "technology"),
            ("data analytics", "PLTR", 0.80, "service"),
            ("Adobe Creative", "ADBE", 0.85, "service"),
            ("Photoshop", "ADBE", 0.90, "direct_product"),
            ("Creative Cloud", "ADBE", 0.85, "service"),
            ("PDF", "ADBE", 0.75, "technology"),
            
            # Food & Beverage - expanded
            ("Starbucks", "SBUX", 0.95, "company_name"),
            ("coffee", "SBUX", 0.70, "product_category"),
            ("Frappuccino", "SBUX", 0.85, "direct_product"),
            ("latte", "SBUX", 0.60, "product_category"),
            ("espresso", "SBUX", 0.65, "product_category"),
            ("mobile order", "SBUX", 0.75, "service"),
            ("rewards program", "SBUX", 0.70, "service"),
            ("McDonald's", "MCD", 0.95, "company_name"),
            ("Big Mac", "MCD", 0.85, "direct_product"),
            ("Happy Meal", "MCD", 0.80, "direct_product"),
            ("McCafe", "MCD", 0.75, "brand"),
            ("Chipotle", "CMG", 0.95, "company_name"),
            ("burrito", "CMG", 0.80, "product_category"),
            ("guac", "CMG", 0.70, "product_category"),
            ("Beyond Meat", "BYND", 0.95, "company_name"),
            ("plant-based meat", "BYND", 0.90, "product_category"),
            ("meat alternative", "BYND", 0.85, "product_category"),
            ("vegan protein", "BYND", 0.80, "product_category"),
            
            # Retail - expanded
            ("Amazon", "AMZN", 0.95, "company_name"),
            ("Prime", "AMZN", 0.80, "service"),
            ("Prime Video", "AMZN", 0.78, "service"),
            ("Alexa", "AMZN", 0.80, "direct_product"),
            ("Echo", "AMZN", 0.80, "direct_product"),
            ("Fire TV", "AMZN", 0.75, "direct_product"),
            ("Kindle", "AMZN", 0.80, "direct_product"),
            ("AWS", "AMZN", 0.75, "service"),
            ("Whole Foods", "AMZN", 0.70, "brand"),
            ("Walmart", "WMT", 0.95, "company_name"),
            ("Walmart+", "WMT", 0.80, "service"),
            ("Target", "TGT", 0.95, "company_name"),
            ("Bullseye", "TGT", 0.75, "brand"),
            ("Home Depot", "HD", 0.95, "company_name"),
            ("DIY", "HD", 0.70, "use_case"),
            ("home improvement", "HD", 0.80, "use_case"),
            ("Costco", "COST", 0.95, "company_name"),
            ("warehouse shopping", "COST", 0.80, "use_case"),
            ("Kirkland", "COST", 0.75, "brand"),
            ("bulk buying", "COST", 0.75, "use_case"),
            
            # Transportation & Mobility - expanded
            ("Uber", "UBER", 0.95, "company_name"),
            ("rideshare", "UBER", 0.80, "service"),
            ("ride sharing", "UBER", 0.80, "service"),
            ("Uber Eats", "UBER", 0.85, "service"),
            ("food delivery", "UBER", 0.70, "service"),
            ("Lyft", "LYFT", 0.95, "company_name"),
            ("ride hailing", "LYFT", 0.80, "service"),
            ("DoorDash", "DASH", 0.95, "company_name"),
            ("delivery app", "DASH", 0.80, "service"),
            ("restaurant delivery", "DASH", 0.85, "service"),
            ("Airbnb", "ABNB", 0.95, "company_name"),
            ("vacation rental", "ABNB", 0.85, "service"),
            ("short-term rental", "ABNB", 0.85, "service"),
            ("home sharing", "ABNB", 0.80, "service"),
            
            # Healthcare & Biotech - expanded
            ("Johnson & Johnson", "JNJ", 0.95, "company_name"),
            ("J&J", "JNJ", 0.90, "company_name"),
            ("Band-Aid", "JNJ", 0.80, "brand"),
            ("Tylenol", "JNJ", 0.75, "brand"),
            ("Pfizer", "PFE", 0.95, "company_name"),
            ("COVID vaccine", "PFE", 0.85, "direct_product"),
            ("coronavirus vaccine", "PFE", 0.85, "direct_product"),
            ("Moderna", "MRNA", 0.95, "company_name"),
            ("mRNA vaccine", "MRNA", 0.90, "technology"),
            ("Teladoc", "TDOC", 0.95, "company_name"),
            ("telemedicine", "TDOC", 0.90, "service"),
            ("virtual doctor", "TDOC", 0.85, "service"),
            ("remote healthcare", "TDOC", 0.80, "service"),
            
            # Cybersecurity - expanded
            ("CrowdStrike", "CRWD", 0.95, "company_name"),
            ("endpoint security", "CRWD", 0.85, "service"),
            ("cybersecurity", "CRWD", 0.80, "industry"),
            ("cyber security", "CRWD", 0.80, "industry"),
            ("Zscaler", "ZS", 0.95, "company_name"),
            ("cloud security", "ZS", 0.85, "service"),
            ("zero trust", "ZS", 0.80, "technology"),
            
            # Energy & Renewables - expanded
            ("solar panels", "ENPH", 0.85, "product_category"),
            ("solar energy", "ENPH", 0.80, "industry"),
            ("renewable energy", "ENPH", 0.75, "industry"),
            ("solar installation", "ENPH", 0.80, "service"),
            ("Enphase", "ENPH", 0.95, "company_name"),
            ("hydrogen fuel", "PLUG", 0.85, "technology"),
            ("fuel cells", "PLUG", 0.85, "technology"),
            ("green energy", "PLUG", 0.75, "industry"),
            
            # E-commerce platforms - expanded
            ("eBay", "EBAY", 0.95, "company_name"),
            ("online auction", "EBAY", 0.85, "service"),
            ("marketplace", "EBAY", 0.75, "service"),
            ("Etsy", "ETSY", 0.95, "company_name"),
            ("handmade", "ETSY", 0.80, "product_category"),
            ("crafts", "ETSY", 0.75, "product_category"),
            ("vintage", "ETSY", 0.70, "product_category"),
            
            # Dating & Social - expanded
            ("Tinder", "MTCH", 0.90, "direct_product"),
            ("Hinge", "MTCH", 0.85, "direct_product"),
            ("Match.com", "MTCH", 0.85, "direct_product"),
            ("online dating", "MTCH", 0.80, "service"),
            ("dating app", "MTCH", 0.85, "service"),
            ("Reddit", "RDDT", 0.95, "company_name"),
            ("subreddit", "RDDT", 0.85, "feature"),
            ("upvote", "RDDT", 0.75, "action"),
            ("memes", "RDDT", 0.70, "content_type"),
            
            # Additional tech terms
            ("smartphone", "AAPL", 0.60, "product_category"),
            ("tablet", "AAPL", 0.55, "product_category"),
            ("laptop", "AAPL", 0.50, "product_category"),
            ("wearable", "AAPL", 0.65, "product_category"),
            ("5G", "QCOM", 0.80, "technology"),
            ("wireless", "QCOM", 0.70, "technology"),
            ("semiconductor", "NVDA", 0.70, "industry"),
            ("chip", "NVDA", 0.65, "product_category"),
            ("processor", "INTC", 0.75, "product_category"),
            ("memory", "MU", 0.80, "product_category"),
            ("storage", "MU", 0.75, "product_category")
        ]
        
        for product, ticker, confidence, mapping_type in product_mappings:
            cursor.execute('''
                INSERT OR REPLACE INTO product_mappings 
                (product_term, ticker, confidence, mapping_type, created_date)
                VALUES (?, ?, ?, ?, ?)
            ''', (product, ticker, confidence, mapping_type, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()
        
    def setup_mapping_rules(self):
        """Define rules for different types of mappings"""
        self.mapping_rules = {
            'direct_mention': {'weight': 1.0, 'threshold': 0.8},
            'product_category': {'weight': 0.7, 'threshold': 0.6},
            'industry_keyword': {'weight': 0.5, 'threshold': 0.5},
            'competitor_analysis': {'weight': 0.6, 'threshold': 0.4},
            'technology_trend': {'weight': 0.8, 'threshold': 0.7}
        }
        
        # Significantly expanded industry keyword mappings
        self.industry_keywords = {
            # Electric Vehicles & Automotive
            'electric vehicle': ['TSLA', 'F', 'GM', 'RIVN', 'LCID'],
            'EV': ['TSLA', 'F', 'GM', 'RIVN', 'LCID'],
            'electric car': ['TSLA', 'F', 'GM', 'RIVN', 'LCID'],
            'autonomous driving': ['TSLA', 'GOOGL', 'NVDA'],
            'self driving': ['TSLA', 'GOOGL', 'NVDA'],
            'EV charging': ['TSLA', 'F', 'GM'],
            'battery technology': ['TSLA', 'F', 'GM'],
            
            # Streaming & Entertainment
            'streaming': ['NFLX', 'DIS', 'AMZN'],
            'video streaming': ['NFLX', 'DIS', 'AMZN'],
            'streaming service': ['NFLX', 'DIS', 'AMZN'],
            'cord cutting': ['NFLX', 'DIS'],
            'binge watching': ['NFLX', 'DIS'],
            
            # Social Media & Communication
            'social media': ['META', 'SNAP', 'TWTR', 'PINS'],
            'social network': ['META', 'SNAP', 'TWTR'],
            'social platform': ['META', 'SNAP', 'TWTR'],
            'messaging app': ['META', 'SNAP'],
            'photo sharing': ['META', 'SNAP', 'PINS'],
            'short video': ['META', 'SNAP'],
            'vertical video': ['META', 'SNAP'],
            
            # Cloud Computing & Enterprise
            'cloud computing': ['AMZN', 'MSFT', 'GOOGL', 'SNOW'],
            'cloud services': ['AMZN', 'MSFT', 'GOOGL'],
            'enterprise software': ['MSFT', 'CRM', 'ORCL'],
            'SaaS': ['MSFT', 'CRM', 'ADBE', 'SNOW'],
            'remote work': ['ZM', 'MSFT', 'SHOP', 'DOCU'],
            'work from home': ['ZM', 'MSFT', 'DOCU'],
            'video conferencing': ['ZM', 'MSFT'],
            'collaboration tools': ['MSFT', 'ZM', 'WORK'],
            
            # Artificial Intelligence & Tech
            'artificial intelligence': ['NVDA', 'GOOGL', 'MSFT', 'AMZN'],
            'AI': ['NVDA', 'GOOGL', 'MSFT', 'AMZN', 'META'],
            'machine learning': ['NVDA', 'GOOGL', 'MSFT', 'AMZN'],
            'deep learning': ['NVDA', 'GOOGL', 'MSFT'],
            'neural network': ['NVDA', 'GOOGL', 'MSFT'],
            'chatbot': ['GOOGL', 'MSFT', 'META'],
            'AI chatbot': ['GOOGL', 'MSFT', 'META'],
            'generative AI': ['NVDA', 'GOOGL', 'MSFT'],
            'LLM': ['NVDA', 'GOOGL', 'MSFT'],
            'large language model': ['NVDA', 'GOOGL', 'MSFT'],
            
            # Gaming
            'gaming': ['RBLX', 'MSFT', 'NVDA', 'EA', 'TTWO', 'ATVI'],
            'video games': ['MSFT', 'EA', 'TTWO', 'ATVI', 'NVDA'],
            'mobile gaming': ['RBLX', 'EA', 'ATVI'],
            'gaming platform': ['RBLX', 'MSFT'],
            'esports': ['MSFT', 'EA', 'TTWO', 'ATVI'],
            'game streaming': ['MSFT', 'NVDA'],
            
            # Fitness & Health
            'fitness': ['PTON', 'LULU', 'NKE', 'UAA'],
            'athletic wear': ['LULU', 'NKE', 'UAA'],
            'activewear': ['LULU', 'NKE', 'UAA'],
            'workout clothes': ['LULU', 'NKE', 'UAA'],
            'home fitness': ['PTON', 'NKE'],
            'fitness subscription': ['PTON'],
            'wellness': ['LULU', 'PTON'],
            'athleisure': ['LULU', 'NKE'],
            
            # Payments & Fintech
            'payments': ['SQ', 'PYPL', 'V', 'MA'],
            'digital payments': ['SQ', 'PYPL', 'V', 'MA'],
            'fintech': ['SQ', 'PYPL', 'COIN'],
            'mobile payments': ['SQ', 'PYPL', 'V', 'MA'],
            'contactless payment': ['V', 'MA', 'SQ'],
            'buy now pay later': ['PYPL', 'SQ'],
            'BNPL': ['PYPL', 'SQ'],
            'cryptocurrency': ['COIN', 'SQ', 'PYPL'],
            'crypto': ['COIN', 'SQ'],
            'bitcoin': ['COIN', 'SQ'],
            'blockchain': ['COIN', 'SQ'],
            
            # E-commerce & Retail
            'e-commerce': ['AMZN', 'SHOP', 'EBAY', 'ETSY'],
            'online shopping': ['AMZN', 'WMT', 'TGT'],
            'retail': ['AMZN', 'WMT', 'HD', 'TGT', 'COST'],
            'marketplace': ['AMZN', 'EBAY', 'ETSY'],
            'online marketplace': ['AMZN', 'EBAY', 'ETSY'],
            'drop shipping': ['SHOP', 'AMZN'],
            'fulfillment': ['AMZN', 'SHOP'],
            
            # Transportation & Mobility
            'rideshare': ['UBER', 'LYFT'],
            'ride sharing': ['UBER', 'LYFT'],
            'food delivery': ['UBER', 'DASH'],
            'delivery': ['UBER', 'DASH', 'AMZN'],
            'gig economy': ['UBER', 'LYFT', 'DASH'],
            'mobility': ['UBER', 'LYFT'],
            'transportation': ['UBER', 'LYFT', 'TSLA'],
            
            # Semiconductors & Hardware
            'semiconductors': ['NVDA', 'AMD', 'INTC', 'QCOM', 'MU'],
            'chips': ['NVDA', 'AMD', 'INTC', 'QCOM', 'MU'],
            'processors': ['NVDA', 'AMD', 'INTC'],
            'graphics cards': ['NVDA', 'AMD'],
            'GPU': ['NVDA', 'AMD'],
            'CPU': ['INTC', 'AMD'],
            'memory chips': ['MU'],
            'data center': ['NVDA', 'INTC', 'AMD'],
            
            # Healthcare & Biotech
            'telemedicine': ['TDOC'],
            'telehealth': ['TDOC'],
            'virtual healthcare': ['TDOC'],
            'digital health': ['TDOC'],
            'biotechnology': ['MRNA', 'PFE', 'JNJ'],
            'pharmaceuticals': ['PFE', 'JNJ', 'MRNA'],
            'vaccines': ['PFE', 'MRNA', 'JNJ'],
            'mRNA': ['MRNA'],
            
            # Energy & Renewables
            'renewable energy': ['ENPH', 'PLUG', 'TSLA'],
            'solar energy': ['ENPH', 'TSLA'],
            'clean energy': ['ENPH', 'PLUG', 'TSLA'],
            'green energy': ['ENPH', 'PLUG', 'TSLA'],
            'hydrogen': ['PLUG'],
            'fuel cells': ['PLUG'],
            'solar panels': ['ENPH'],
            
            # Cybersecurity
            'cybersecurity': ['CRWD', 'ZS', 'OKTA'],
            'cyber security': ['CRWD', 'ZS', 'OKTA'],
            'endpoint security': ['CRWD'],
            'cloud security': ['ZS', 'CRWD'],
            'zero trust': ['ZS', 'OKTA'],
            'identity management': ['OKTA'],
            
            # Food & Beverage
            'fast food': ['MCD', 'YUM', 'CMG'],
            'coffee': ['SBUX'],
            'restaurant': ['MCD', 'SBUX', 'CMG', 'YUM'],
            'plant-based': ['BYND'],
            'meat alternative': ['BYND'],
            'vegan': ['BYND'],
            
            # Real Estate & Travel
            'vacation rental': ['ABNB'],
            'short-term rental': ['ABNB'],
            'home sharing': ['ABNB'],
            'travel': ['ABNB', 'UBER'],
            'hospitality': ['ABNB'],
            
            # Work & Productivity
            'digital signature': ['DOCU'],
            'document management': ['DOCU'],
            'CRM': ['CRM'],
            'customer relationship': ['CRM'],
            'sales software': ['CRM'],
            'team collaboration': ['MSFT', 'ZM', 'WORK'],
            'productivity software': ['MSFT', 'ADBE'],
            
            # Subscription & Content
            'subscription': ['NFLX', 'DIS', 'PTON', 'ADBE'],
            'content creation': ['ADBE', 'META', 'GOOGL'],
            'creative software': ['ADBE'],
            'photo editing': ['ADBE'],
            'video editing': ['ADBE'],
            
            # Emerging Tech
            'metaverse': ['META', 'RBLX', 'NVDA'],
            'virtual reality': ['META', 'NVDA'],
            'VR': ['META', 'NVDA'],
            'augmented reality': ['AAPL', 'SNAP', 'META'],
            'AR': ['AAPL', 'SNAP', 'META'],
            'mixed reality': ['MSFT', 'META'],
            'Web3': ['COIN', 'META'],
            'NFT': ['COIN', 'META'],
            'decentralized': ['COIN']
        }
    
    def get_google_trends_data(self, keyword: str) -> dict:
        """Enhanced Google Trends data with 12-month comparison"""
        try:
            # Get 12-month historical data
            self.pytrends.build_payload([keyword], cat=0, timeframe='today 12-m', geo='US', gprop='')
            historical_data = self.pytrends.interest_over_time()
            
            time.sleep(1)  # Rate limiting
            
            # Get 7-day recent data
            self.pytrends.build_payload([keyword], cat=0, timeframe='now 7-d', geo='US', gprop='')
            recent_data = self.pytrends.interest_over_time()
            
            time.sleep(1)  # Rate limiting
            
            if not historical_data.empty and not recent_data.empty:
                # Calculate historical average (12 months)
                historical_avg = int(historical_data[keyword].mean())
                
                # Calculate recent average (7 days)
                recent_avg = int(recent_data[keyword].mean())
                recent_max = int(recent_data[keyword].max())
                
                # Calculate growth rate comparing recent to historical
                growth_rate = ((recent_avg - historical_avg) / historical_avg * 100) if historical_avg > 0 else 0
                
                # Determine trend momentum
                if growth_rate > 100:
                    momentum = "explosive"
                elif growth_rate > 50:
                    momentum = "surging"
                elif growth_rate > 20:
                    momentum = "rising"
                elif growth_rate > -20:
                    momentum = "stable"
                elif growth_rate > -50:
                    momentum = "declining"
                else:
                    momentum = "falling"
                
                return {
                    'current_interest': recent_max,
                    'recent_average': recent_avg,
                    'historical_average': historical_avg,
                    'growth_rate': float(growth_rate),
                    'trending': growth_rate > 50,
                    'momentum': momentum,
                    'volatility': float(recent_data[keyword].std()) if len(recent_data) > 1 else 0
                }
            
        except Exception as e:
            logging.warning(f"Google Trends error for '{keyword}': {e}")
            
        return {
            'current_interest': 0, 
            'recent_average': 0,
            'historical_average': 0,
            'growth_rate': 0, 
            'trending': False,
            'momentum': 'unknown',
            'volatility': 0
        }
    
    def get_enhanced_news_sentiment(self, keyword: str) -> tuple:
        """Enhanced news sentiment with multiple sources and caching"""
        try:
            # Check cache first
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT AVG(sentiment_score), COUNT(*) as count, AVG(relevance_score)
                FROM news_cache 
                WHERE keyword = ? AND published_date >= ?
            ''', (keyword, (datetime.now() - timedelta(hours=6)).isoformat()))
            
            cached_result = cursor.fetchone()
            
            if cached_result and cached_result[1] > 2:  # At least 3 cached articles
                avg_sentiment = cached_result[0] or 0
                relevance = cached_result[2] or 0.5
                conn.close()
                return self._sentiment_to_label(avg_sentiment), avg_sentiment, relevance
            
            # Multiple free news sources
            news_sources = [
                f"https://news.google.com/rss/search?q={keyword.replace(' ', '%20')}&hl=en-US&gl=US&ceid=US:en",
                f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={keyword}&region=US&lang=en-US",
                "https://rss.cnn.com/rss/money_news_companies.rss",
                "https://feeds.bloomberg.com/markets/news.rss",
                "https://www.reddit.com/r/stocks/.rss"  # Alternative source
            ]
            
            all_articles = []
            for source in news_sources:
                try:
                    feed = feedparser.parse(source)
                    for entry in feed.entries[:3]:  # Limit per source
                        title = entry.get('title', '')
                        summary = entry.get('summary', '')
                        
                        # Check relevance to keyword
                        relevance = self._calculate_article_relevance(keyword, title, summary)
                        if relevance > 0.3:  # Only include relevant articles
                            all_articles.append({
                                'title': title,
                                'summary': summary,
                                'link': entry.get('link', ''),
                                'published': entry.get('published', ''),
                                'source': source,
                                'relevance': relevance
                            })
                except Exception as e:
                    logging.warning(f"RSS feed error for {source}: {e}")
                    continue
            
            if not all_articles:
                conn.close()
                return "neutral", 0.0, 0.0
            
            # Calculate enhanced sentiment
            sentiment_scores = []
            relevance_scores = []
            
            for article in all_articles:
                text = f"{article['title']} {article['summary']}".lower()
                sentiment_score = self._calculate_enhanced_sentiment(text, keyword)
                sentiment_scores.append(sentiment_score)
                relevance_scores.append(article['relevance'])
                
                # Cache with enhanced data
                cursor.execute('''
                    INSERT OR REPLACE INTO news_cache 
                    (keyword, title, summary, url, published_date, sentiment_score, source, relevance_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (keyword, article['title'], article['summary'], 
                     article['link'], datetime.now().isoformat(), 
                     sentiment_score, article['source'], article['relevance']))
            
            conn.commit()
            conn.close()
            
            # Weighted average by relevance
            if sentiment_scores and relevance_scores:
                weighted_sentiment = np.average(sentiment_scores, weights=relevance_scores)
                avg_relevance = np.mean(relevance_scores)
            else:
                weighted_sentiment = 0.0
                avg_relevance = 0.0
            
            return self._sentiment_to_label(weighted_sentiment), weighted_sentiment, avg_relevance
            
        except Exception as e:
            logging.error(f"Enhanced news sentiment error: {e}")
            return "neutral", 0.0, 0.0
    
    def _calculate_article_relevance(self, keyword: str, title: str, summary: str) -> float:
        """Calculate how relevant an article is to the keyword"""
        text = f"{title} {summary}".lower()
        keyword_lower = keyword.lower()
        
        # Direct keyword mentions
        keyword_count = text.count(keyword_lower)
        
        # Related terms
        keyword_words = set(keyword_lower.split())
        text_words = set(text.split())
        word_overlap = len(keyword_words.intersection(text_words))
        
        # Length normalization
        text_length = len(text.split())
        
        if text_length == 0:
            return 0.0
        
        # Calculate relevance score
        direct_relevance = min(keyword_count * 0.4, 1.0)
        word_relevance = min(word_overlap / len(keyword_words) * 0.6, 1.0)
        
        return direct_relevance + word_relevance
    
    def _calculate_enhanced_sentiment(self, text: str, keyword: str) -> float:
        """Enhanced sentiment calculation with context awareness"""
        # Expanded sentiment word lists
        positive_words = [
            'surge', 'soar', 'boom', 'growth', 'increase', 'rise', 'up', 'high', 'strong',
            'positive', 'good', 'great', 'excellent', 'success', 'profit', 'gain', 'bullish',
            'breakthrough', 'innovation', 'launch', 'new', 'record', 'beat', 'exceed',
            'amazing', 'outstanding', 'impressive', 'milestone', 'achievement', 'winner',
            'expanding', 'momentum', 'rally', 'outperform', 'upgrade', 'buy', 'recommend',
            'popular', 'trending', 'viral', 'hot', 'demand', 'love', 'favorite'
        ]
        
        negative_words = [
            'drop', 'fall', 'decline', 'crash', 'plunge', 'down', 'low', 'weak', 'loss',
            'negative', 'bad', 'poor', 'terrible', 'fail', 'miss', 'bearish', 'concern',
            'problem', 'issue', 'controversy', 'scandal', 'recall', 'lawsuit', 'fine',
            'disappointing', 'struggling', 'challenges', 'difficulties', 'warning', 'risk',
            'downgrade', 'sell', 'avoid', 'trouble', 'crisis', 'bankruptcy', 'layoffs'
        ]
        
        # Context-specific modifiers
        context_amplifiers = ['very', 'extremely', 'significantly', 'dramatically', 'massive']
        context_reducers = ['slightly', 'somewhat', 'minor', 'small', 'modest']
        
        words = text.lower().split()
        total_words = len(words)
        
        if total_words == 0:
            return 0.0
        
        positive_score = 0
        negative_score = 0
        
        for i, word in enumerate(words):
            # Check for amplifiers/reducers
            multiplier = 1.0
            if i > 0:
                prev_word = words[i-1]
                if prev_word in context_amplifiers:
                    multiplier = 1.5
                elif prev_word in context_reducers:
                    multiplier = 0.5
            
            # Score positive words
            if any(pos in word for pos in positive_words):
                positive_score += multiplier
            
            # Score negative words
            if any(neg in word for neg in negative_words):
                negative_score += multiplier
        
        # Calculate final sentiment with keyword proximity boost
        net_sentiment = positive_score - negative_score
        keyword_boost = self._calculate_keyword_proximity_boost(text, keyword)
        
        # Normalize and apply keyword boost
        sentiment_score = (net_sentiment / total_words) * 10 * keyword_boost
        return max(-1.0, min(1.0, sentiment_score))
    
    def _calculate_keyword_proximity_boost(self, text: str, keyword: str) -> float:
        """Boost sentiment based on proximity to keyword mentions"""
        words = text.lower().split()
        keyword_lower = keyword.lower()
        
        # Find keyword positions
        keyword_positions = []
        for i, word in enumerate(words):
            if keyword_lower in word:
                keyword_positions.append(i)
        
        if not keyword_positions:
            return 1.0  # No keyword found, no boost
        
        # Calculate average distance from sentiment words to keywords
        sentiment_words = ['surge', 'boom', 'growth', 'strong', 'positive', 'excellent', 
                          'drop', 'fall', 'decline', 'weak', 'negative', 'poor']
        
        total_proximity = 0
        sentiment_count = 0
        
        for i, word in enumerate(words):
            if any(sent in word for sent in sentiment_words):
                min_distance = min(abs(i - pos) for pos in keyword_positions)
                proximity = max(0, 10 - min_distance) / 10  # Closer = higher boost
                total_proximity += proximity
                sentiment_count += 1
        
        if sentiment_count == 0:
            return 1.0
        
        avg_proximity = total_proximity / sentiment_count
        return 1.0 + (avg_proximity * 0.5)  # Boost up to 1.5x
    
    def analyze_trend(self, trend: str, use_live_data: bool = True) -> TrendAnalysis:
        """Enhanced main function to analyze a trend and map to companies"""
        logging.info(f"Analyzing trend: {trend}")
        
        # Get enhanced Google Trends data
        trends_data = {'current_interest': 1000, 'growth_rate': 100.0, 'momentum': 'stable', 'historical_average': 500}
        if use_live_data:
            trends_data = self.get_google_trends_data(trend)
        
        # Get enhanced news sentiment
        news_sentiment, sentiment_score, relevance = ("neutral", 0.0, 0.5)
        if use_live_data:
            news_sentiment, sentiment_score, relevance = self.get_enhanced_news_sentiment(trend)
        
        mapped_companies = []
        
        # Enhanced mapping with multiple strategies
        strategies = [
            self._find_direct_company_matches,
            self._find_product_matches,
            self._find_industry_matches,
            self._find_fuzzy_matches,
            self._find_technology_matches,
            self._find_competitive_matches
        ]
        
        for strategy in strategies:
            try:
                matches = strategy(trend)
                mapped_companies.extend(matches)
            except Exception as e:
                logging.warning(f"Strategy {strategy.__name__} failed: {e}")
                continue
        
        # Enhanced deduplication and ranking
        unique_companies = self._enhanced_deduplicate_and_rank(mapped_companies, trends_data, sentiment_score)
        
        # Enhanced stock data integration
        if use_live_data:
            for company in unique_companies[:10]:  # Top 10 for better coverage
                try:
                    stock_data = self.get_enhanced_stock_data(company.ticker)
                    if stock_data:
                        # Multi-factor confidence adjustment
                        sentiment_multiplier = self._calculate_sentiment_multiplier(news_sentiment, sentiment_score)
                        momentum_multiplier = self._calculate_momentum_multiplier(trends_data.get('momentum', 'stable'))
                        volume_multiplier = self._calculate_volume_multiplier(stock_data)
                        
                        total_multiplier = sentiment_multiplier * momentum_multiplier * volume_multiplier
                        company.confidence_score *= total_multiplier
                        
                        # Update market cap with live data
                        if stock_data.get('market_cap'):
                            company.market_cap = stock_data['market_cap'] / 1e9
                            
                except Exception as e:
                    logging.warning(f"Stock data error for {company.ticker}: {e}")
                    continue
        
        # Re-sort after confidence adjustments
        unique_companies.sort(key=lambda x: x.relevance_score, reverse=True)
        
        # Calculate enhanced total confidence
        top_companies = unique_companies[:5]
        total_confidence = sum(company.confidence_score for company in top_companies)
        
        # Create enhanced analysis
        analysis = TrendAnalysis(
            trend=trend,
            search_volume=trends_data['current_interest'],
            growth_rate=trends_data['growth_rate'],
            trend_type=self._classify_enhanced_trend_type(trend, trends_data),
            mapped_companies=unique_companies,
            total_confidence=total_confidence,
            news_sentiment=news_sentiment,
            trend_momentum=trends_data.get('momentum', 'stable'),
            historical_avg=trends_data.get('historical_average', 0)
        )
        
        # Save enhanced trend mapping
        self.save_enhanced_trend_mapping(analysis, sentiment_score, relevance)
        
        return analysis
    
    def _find_technology_matches(self, trend: str) -> List[CompanyMapping]:
        """Find companies through technology trend analysis"""
        matches = []
        trend_lower = trend.lower()
        
        # Technology trend patterns
        tech_patterns = {
            r'\b(ai|artificial intelligence|machine learning|deep learning)\b': ['NVDA', 'GOOGL', 'MSFT', 'AMZN'],
            r'\b(5g|wireless|mobile)\b': ['QCOM', 'AAPL', 'GOOGL'],
            r'\b(cloud|saas|software as a service)\b': ['AMZN', 'MSFT', 'GOOGL', 'CRM'],
            r'\b(electric|ev|battery)\b': ['TSLA', 'F', 'GM', 'RIVN'],
            r'\b(crypto|bitcoin|blockchain)\b': ['COIN', 'SQ', 'PYPL'],
            r'\b(metaverse|vr|virtual reality|ar|augmented reality)\b': ['META', 'NVDA', 'MSFT'],
            r'\b(streaming|video|content)\b': ['NFLX', 'DIS', 'GOOGL'],
            r'\b(social|social media|platform)\b': ['META', 'SNAP', 'TWTR', 'PINS'],
            r'\b(gaming|esports|game)\b': ['RBLX', 'MSFT', 'EA', 'TTWO', 'ATVI'],
            r'\b(fintech|payments|digital payment)\b': ['SQ', 'PYPL', 'V', 'MA']
        }
        
        for pattern, tickers in tech_patterns.items():
            if re.search(pattern, trend_lower):
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                for ticker in tickers:
                    cursor.execute('''
                        SELECT company_name, sector, market_cap 
                        FROM companies WHERE ticker = ?
                    ''', (ticker,))
                    
                    result = cursor.fetchone()
                    if result:
                        company_name, sector, market_cap = result
                        confidence = 0.7 * self._calculate_pattern_strength(trend, pattern)
                        
                        matches.append(CompanyMapping(
                            ticker=ticker,
                            company_name=company_name,
                            confidence_score=confidence,
                            mapping_type="technology_trend",
                            sector=sector,
                            market_cap=market_cap,
                            relevance_score=self._calculate_relevance_score(market_cap, confidence)
                        ))
                
                conn.close()
        
        return matches
    
    def _find_competitive_matches(self, trend: str) -> List[CompanyMapping]:
        """Find companies through competitive analysis"""
        matches = []
        
        # Competitive clusters - when one is mentioned, others become relevant
        competitive_clusters = {
            'TSLA': ['F', 'GM', 'RIVN', 'LCID'],
            'AAPL': ['GOOGL', 'MSFT', 'META'],
            'NFLX': ['DIS', 'AMZN'],
            'META': ['SNAP', 'TWTR', 'PINS'],
            'NVDA': ['AMD', 'INTC'],
            'UBER': ['LYFT', 'DASH'],
            'PYPL': ['SQ', 'V', 'MA'],
            'AMZN': ['SHOP', 'WMT', 'TGT'],
            'LULU': ['NKE', 'UAA'],
            'SBUX': ['MCD', 'CMG']
        }
        
        # Find direct mentions first
        trend_lower = trend.lower()
        mentioned_tickers = []
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT ticker, company_name FROM companies')
        all_companies = cursor.fetchall()
        
        for ticker, company_name in all_companies:
            if (ticker.lower() in trend_lower or 
                company_name.lower() in trend_lower):
                mentioned_tickers.append(ticker)
        
        # Add competitive matches
        for mentioned_ticker in mentioned_tickers:
            if mentioned_ticker in competitive_clusters:
                for competitor_ticker in competitive_clusters[mentioned_ticker]:
                    cursor.execute('''
                        SELECT company_name, sector, market_cap 
                        FROM companies WHERE ticker = ?
                    ''', (competitor_ticker,))
                    
                    result = cursor.fetchone()
                    if result:
                        company_name, sector, market_cap = result
                        confidence = 0.4  # Lower confidence for competitive matches
                        
                        matches.append(CompanyMapping(
                            ticker=competitor_ticker,
                            company_name=company_name,
                            confidence_score=confidence,
                            mapping_type="competitive_analysis",
                            sector=sector,
                            market_cap=market_cap,
                            relevance_score=self._calculate_relevance_score(market_cap, confidence)
                        ))
        
        conn.close()
        return matches
    
    def _calculate_pattern_strength(self, trend: str, pattern: str) -> float:
        """Calculate how strongly a pattern matches the trend"""
        matches = re.findall(pattern, trend.lower())
        word_count = len(trend.split())
        
        if word_count == 0:
            return 0.5
        
        match_density = len(matches) / word_count
        return min(match_density * 2, 1.0)  # Max strength of 1.0
    
    def _enhanced_deduplicate_and_rank(self, companies: List[CompanyMapping], trends_data: dict, sentiment_score: float) -> List[CompanyMapping]:
        """Enhanced deduplication with trend and sentiment weighting"""
        # Group by ticker and combine scores
        ticker_map = {}
        
        for company in companies:
            if company.ticker not in ticker_map:
                ticker_map[company.ticker] = company
            else:
                # Combine confidences using weighted average
                existing = ticker_map[company.ticker]
                total_weight = existing.confidence_score + company.confidence_score
                
                # Keep the mapping type with higher confidence
                if company.confidence_score > existing.confidence_score:
                    existing.mapping_type = f"{existing.mapping_type}+{company.mapping_type}"
                
                # Weighted average of confidence scores
                existing.confidence_score = min(
                    (existing.confidence_score * 0.6 + company.confidence_score * 0.4),
                    0.98
                )
        
        unique_companies = list(ticker_map.values())
        
        # Apply trend momentum and sentiment adjustments
        for company in unique_companies:
            # Trend momentum adjustment
            momentum = trends_data.get('momentum', 'stable')
            momentum_multiplier = {
                'explosive': 1.3,
                'surging': 1.2,
                'rising': 1.1,
                'stable': 1.0,
                'declining': 0.9,
                'falling': 0.8
            }.get(momentum, 1.0)
            
            # Sentiment adjustment
            if sentiment_score > 0.5:
                sentiment_multiplier = 1.1
            elif sentiment_score < -0.5:
                sentiment_multiplier = 0.9
            else:
                sentiment_multiplier = 1.0
            
            # Apply adjustments
            company.confidence_score *= momentum_multiplier * sentiment_multiplier
            company.relevance_score = self._calculate_relevance_score(company.market_cap, company.confidence_score)
        
        # Sort by enhanced relevance score
        unique_companies.sort(key=lambda x: x.relevance_score, reverse=True)
        
        return unique_companies
    
    def get_enhanced_stock_data(self, ticker: str) -> dict:
        """Enhanced stock data with additional metrics"""
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period="10d")  # Extended period
            info = stock.info
            
            if hist.empty:
                return {}
            
            current_price = float(hist['Close'].iloc[-1])
            prev_price = float(hist['Close'].iloc[-2]) if len(hist) > 1 else current_price
            volume = int(hist['Volume'].iloc[-1])
            avg_volume = int(hist['Volume'].mean()) if len(hist) > 1 else volume
            
            # Calculate volatility
            returns = hist['Close'].pct_change().dropna()
            volatility = float(returns.std() * np.sqrt(252)) if len(returns) > 1 else 0.0
            
            # Calculate volume ratio
            volume_ratio = volume / avg_volume if avg_volume > 0 else 1.0
            
            return {
                'current_price': current_price,
                'previous_close': prev_price,
                'daily_change': ((current_price - prev_price) / prev_price * 100) if prev_price > 0 else 0,
                'volume': volume,
                'avg_volume': avg_volume,
                'volume_ratio': volume_ratio,
                'volatility': volatility,
                'market_cap': info.get('marketCap', 0),
                'sector': info.get('sector', 'Unknown'),
                'beta': info.get('beta', 1.0),
                'pe_ratio': info.get('trailingPE', 0)
            }
            
        except Exception as e:
            logging.warning(f"Enhanced stock data error for {ticker}: {e}")
            return {}
    
    def _calculate_sentiment_multiplier(self, sentiment_label: str, sentiment_score: float) -> float:
        """Calculate sentiment-based confidence multiplier"""
        base_multipliers = {
            'positive': 1.15,
            'neutral': 1.0,
            'negative': 0.85
        }
        
        base = base_multipliers.get(sentiment_label, 1.0)
        
        # Fine-tune based on sentiment score magnitude
        if abs(sentiment_score) > 0.7:
            base *= 1.1  # Strong sentiment gets additional boost
        
        return base
    
    def _calculate_momentum_multiplier(self, momentum: str) -> float:
        """Calculate momentum-based confidence multiplier"""
        multipliers = {
            'explosive': 1.25,
            'surging': 1.15,
            'rising': 1.05,
            'stable': 1.0,
            'declining': 0.95,
            'falling': 0.85,
            'unknown': 1.0
        }
        
        return multipliers.get(momentum, 1.0)
    
    def _calculate_volume_multiplier(self, stock_data: dict) -> float:
        """Calculate volume-based confidence multiplier"""
        volume_ratio = stock_data.get('volume_ratio', 1.0)
        
        if volume_ratio > 3.0:
            return 1.15  # Very high volume
        elif volume_ratio > 2.0:
            return 1.1   # High volume
        elif volume_ratio > 1.5:
            return 1.05  # Above average volume
        elif volume_ratio < 0.5:
            return 0.95  # Low volume
        else:
            return 1.0   # Normal volume
    
    def _classify_enhanced_trend_type(self, trend: str, trends_data: dict) -> str:
        """Enhanced trend classification with momentum consideration"""
        trend_lower = trend.lower()
        momentum = trends_data.get('momentum', 'stable')
        
        # Primary classification
        if any(word in trend_lower for word in ['earnings', 'revenue', 'profit', 'loss', 'report', 'guidance']):
            primary_type = 'financial_news'
        elif any(word in trend_lower for word in ['new', 'launch', 'release', 'unveil', 'announce', 'debut']):
            primary_type = 'product_launch'
        elif any(word in trend_lower for word in ['scandal', 'controversy', 'problem', 'issue', 'lawsuit', 'investigation']):
            primary_type = 'negative_news'
        elif any(word in trend_lower for word in ['acquisition', 'merger', 'buyout', 'deal', 'partnership']):
            primary_type = 'corporate_action'
        elif any(word in trend_lower for word in ['ai', 'artificial intelligence', 'blockchain', 'metaverse', '5g']):
            primary_type = 'technology_trend'
        elif any(word in trend_lower for word in ['surge', 'boom', 'viral', 'trending', 'popular', 'exploding']):
            primary_type = 'viral_trend'
        else:
            primary_type = 'general_interest'
        
        # Add momentum modifier
        if momentum in ['explosive', 'surging']:
            return f"{primary_type}_explosive"
        elif momentum in ['declining', 'falling']:
            return f"{primary_type}_declining"
        else:
            return primary_type
    
    def save_enhanced_trend_mapping(self, analysis: TrendAnalysis, sentiment_score: float, relevance: float):
        """Save enhanced trend mapping with additional metrics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for company in analysis.mapped_companies[:10]:  # Save top 10 mappings
            stock_data = self.get_enhanced_stock_data(company.ticker)
            current_price = stock_data.get('current_price', 0)
            volume = stock_data.get('volume', 0)
            
            cursor.execute('''
                INSERT INTO trend_history 
                (trend, ticker, confidence, date_mapped, stock_price, volume, search_volume, sentiment_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (analysis.trend, company.ticker, company.confidence_score, 
                  datetime.now().isoformat(), current_price, volume, 
                  analysis.search_volume, sentiment_score))
        
        conn.commit()
        conn.close()
    
    def generate_enhanced_trend_report(self, analysis: TrendAnalysis) -> str:
        """Generate enhanced formatted report"""
        momentum_emoji = {
            'explosive': '🚀',
            'surging': '📈',
            'rising': '⬆️',
            'stable': '➡️',
            'declining': '⬇️',
            'falling': '📉',
            'unknown': '❓'
        }
        
        sentiment_emoji = {
            'positive': '😊',
            'neutral': '😐',
            'negative': '😟'
        }
        
        report = f"""
🔍 === ENHANCED TREND ANALYSIS REPORT ===
Trend: "{analysis.trend}"
Search Volume: {analysis.search_volume:,} (Historical Avg: {analysis.historical_avg:,})
Growth Rate: {analysis.growth_rate:.1f}%
Momentum: {analysis.trend_momentum.title()} {momentum_emoji.get(analysis.trend_momentum, '')}
Sentiment: {analysis.news_sentiment.upper()} {sentiment_emoji.get(analysis.news_sentiment, '')}
Trend Type: {analysis.trend_type.replace('_', ' ').title()}
Total Confidence: {analysis.total_confidence:.2f}

📊 TOP COMPANY MATCHES:
"""
        
        for i, company in enumerate(analysis.mapped_companies[:7], 1):
            stock_data = self.get_enhanced_stock_data(company.ticker)
            
            price_info = ""
            volume_info = ""
            
            if stock_data:
                daily_change = stock_data['daily_change']
                change_emoji = "📈" if daily_change > 0 else "📉" if daily_change < 0 else "➡️"
                price_info = f" | ${stock_data['current_price']:.2f} ({daily_change:+.1f}%) {change_emoji}"
                
                volume_ratio = stock_data.get('volume_ratio', 1.0)
                if volume_ratio > 2.0:
                    volume_info = f" | Volume: {volume_ratio:.1f}x avg 📊"
                elif volume_ratio > 1.5:
                    volume_info = f" | Volume: {volume_ratio:.1f}x avg"
            
            confidence_stars = "⭐" * min(int(company.confidence_score * 5), 5)
            
            report += f"""
{i}. {company.ticker} - {company.company_name} {confidence_stars}
   📈 Confidence: {company.confidence_score:.3f} | 🔗 Mapping: {company.mapping_type}
   🏢 Sector: {company.sector} | 💰 Market Cap: ${company.market_cap:,.0f}B
   🎯 Relevance: {company.relevance_score:.3f}{price_info}{volume_info}
"""
        
        # Add trend insights
        if analysis.growth_rate > 100:
            report += f"\n🔥 INSIGHT: Explosive trend growth suggests high market interest!"
        elif analysis.growth_rate > 50:
            report += f"\n💡 INSIGHT: Strong trend momentum indicates emerging opportunity."
        elif analysis.growth_rate < -50:
            report += f"\n⚠️  INSIGHT: Declining trend may indicate waning interest."
        
        if analysis.news_sentiment == "positive" and analysis.total_confidence > 3.0:
            report += f"\n✅ INSIGHT: Strong positive sentiment with high confidence mappings."
        elif analysis.news_sentiment == "negative":
            report += f"\n🚨 INSIGHT: Negative sentiment detected - monitor for risks."
        
        return report
    
    # Keep all existing methods (with minor enhancements)
    def _find_direct_company_matches(self, trend: str) -> List[CompanyMapping]:
        """Enhanced direct company matching"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT ticker, company_name, sector, market_cap 
            FROM companies
        ''')
        
        companies = cursor.fetchall()
        conn.close()
        
        matches = []
        trend_lower = trend.lower()
        
        for ticker, company_name, sector, market_cap in companies:
            company_lower = company_name.lower()
            ticker_lower = ticker.lower()
            
            # Enhanced matching logic
            exact_ticker_match = ticker_lower in trend_lower
            exact_name_match = company_lower in trend_lower
            partial_name_match = any(word in trend_lower for word in company_lower.split() if len(word) > 3)
            
            if exact_ticker_match:
                confidence = 0.98
            elif exact_name_match:
                confidence = 0.95
            elif partial_name_match:
                confidence = 0.85
            else:
                continue
            
            matches.append(CompanyMapping(
                ticker=ticker,
                company_name=company_name,
                confidence_score=confidence,
                mapping_type="direct_mention",
                sector=sector,
                market_cap=market_cap,
                relevance_score=self._calculate_relevance_score(market_cap, confidence)
            ))
        
        return matches
    
    def _find_product_matches(self, trend: str) -> List[CompanyMapping]:
        """Enhanced product matching with context awareness"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT pm.product_term, pm.ticker, pm.confidence, pm.mapping_type, 
                   c.company_name, c.sector, c.market_cap
            FROM product_mappings pm
            JOIN companies c ON pm.ticker = c.ticker
        ''')
        
        mappings = cursor.fetchall()
        conn.close()
        
        matches = []
        trend_lower = trend.lower()
        
        for product_term, ticker, base_confidence, mapping_type, company_name, sector, market_cap in mappings:
            if product_term.lower() in trend_lower:
                # Enhanced context boost calculation
                context_boost = self._calculate_enhanced_context_boost(trend, product_term)
                final_confidence = min(base_confidence * context_boost, 0.98)
                
                matches.append(CompanyMapping(
                    ticker=ticker,
                    company_name=company_name,
                    confidence_score=final_confidence,
                    mapping_type=f"product_{mapping_type}",
                    sector=sector,
                    market_cap=market_cap,
                    relevance_score=self._calculate_relevance_score(market_cap, final_confidence)
                ))
        
        return matches
    
    def _calculate_enhanced_context_boost(self, trend: str, product: str) -> float:
        """Enhanced context boost with more sophisticated analysis"""
        trend_lower = trend.lower()
        
        # Positive indicators with weights
        positive_indicators = {
            'new': 0.20, 'launch': 0.25, 'release': 0.20, 'popular': 0.15, 'trending': 0.15,
            'viral': 0.20, 'surge': 0.20, 'boom': 0.25, 'hot': 0.15, 'demand': 0.15,
            'record': 0.20, 'best': 0.15, 'top': 0.10, 'leading': 0.15, 'innovative': 0.20
        }
        
        # Negative indicators with weights
        negative_indicators = {
            'problem': -0.30, 'issue': -0.25, 'recall': -0.40, 'controversy': -0.35,
            'lawsuit': -0.35, 'fine': -0.30, 'scandal': -0.40, 'failure': -0.35,
            'decline': -0.25, 'drop': -0.20, 'fall': -0.20, 'weak': -0.25
        }
        
        boost = 1.0
        
        # Apply positive boosts
        for indicator, weight in positive_indicators.items():
            if indicator in trend_lower:
                boost += weight
        
        # Apply negative penalties
        for indicator, weight in negative_indicators.items():
            if indicator in trend_lower:
                boost += weight  # weight is negative
        
        # Proximity bonus - if product term is close to boost words
        words = trend_lower.split()
        product_lower = product.lower()
        
        try:
            product_index = words.index(product_lower)
            for i, word in enumerate(words):
                if word in positive_indicators:
                    distance = abs(i - product_index)
                    if distance <= 3:  # Within 3 words
                        boost += 0.1 * (4 - distance) / 4  # Closer = bigger boost
        except ValueError:
            pass  # Product term not found as exact word
        
        return max(boost, 0.3)  # Minimum boost of 0.3
    
    def _find_industry_matches(self, trend: str) -> List[CompanyMapping]:
        """Enhanced industry matching - existing method kept"""
        matches = []
        trend_lower = trend.lower()
        
        for keyword, tickers in self.industry_keywords.items():
            if keyword in trend_lower:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                for ticker in tickers:
                    cursor.execute('''
                        SELECT company_name, sector, market_cap 
                        FROM companies WHERE ticker = ?
                    ''', (ticker,))
                    
                    result = cursor.fetchone()
                    if result:
                        company_name, sector, market_cap = result
                        confidence = 0.6 * self._calculate_keyword_relevance(trend, keyword)
                        
                        matches.append(CompanyMapping(
                            ticker=ticker,
                            company_name=company_name,
                            confidence_score=confidence,
                            mapping_type="industry_keyword",
                            sector=sector,
                            market_cap=market_cap,
                            relevance_score=self._calculate_relevance_score(market_cap, confidence)
                        ))
                
                conn.close()
        
        return matches
    
    def _find_fuzzy_matches(self, trend: str) -> List[CompanyMapping]:
        """Enhanced fuzzy matching - existing method kept"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT DISTINCT product_term, ticker FROM product_mappings
        ''')
        
        all_terms = cursor.fetchall()
        conn.close()
        
        matches = []
        
        # Use fuzzy matching to find similar terms
        term_list = [term[0] for term in all_terms]
        fuzzy_results = process.extract(trend, term_list, limit=5, scorer=fuzz.token_sort_ratio)
        
        for match, score in fuzzy_results:
            if score > 70:  # Threshold for fuzzy matching
                # Find the ticker for this term
                ticker = next(ticker for term, ticker in all_terms if term == match)
                
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT company_name, sector, market_cap 
                    FROM companies WHERE ticker = ?
                ''', (ticker,))
                
                result = cursor.fetchone()
                conn.close()
                
                if result:
                    company_name, sector, market_cap = result
                    confidence = (score / 100) * 0.7  # Scale down fuzzy matches
                    
                    matches.append(CompanyMapping(
                        ticker=ticker,
                        company_name=company_name,
                        confidence_score=confidence,
                        mapping_type="fuzzy_match",
                        sector=sector,
                        market_cap=market_cap,
                        relevance_score=self._calculate_relevance_score(market_cap, confidence)
                    ))
        
        return matches
    
    def _calculate_relevance_score(self, market_cap: float, confidence: float) -> float:
        """Enhanced relevance score calculation"""
        # Normalize market cap (log scale) and combine with confidence
        normalized_market_cap = min(np.log10(market_cap + 1) / 7, 1.0)  # Cap at log10(10M)
        
        # Weight confidence more heavily than market cap
        relevance = (confidence * 0.75) + (normalized_market_cap * 0.25)
        
        return relevance
    
    def _calculate_keyword_relevance(self, trend: str, keyword: str) -> float:
        """Enhanced keyword relevance - existing method kept"""
        trend_words = set(trend.lower().split())
        keyword_words = set(keyword.lower().split())
        
        overlap = len(trend_words.intersection(keyword_words))
        total_words = len(keyword_words)
        
        return overlap / total_words if total_words > 0 else 0.5
    
    def _sentiment_to_label(self, score: float) -> str:
        """Enhanced sentiment labeling"""
        if score > 0.4:
            return "positive"
        elif score < -0.4:
            return "negative"
        else:
            return "neutral"
    
    def get_trend_history(self, ticker: str, days: int = 30) -> List[dict]:
        """Enhanced trend history - existing method kept"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT trend, confidence, date_mapped, stock_price, volume, search_volume, sentiment_score
            FROM trend_history 
            WHERE ticker = ? AND date_mapped >= ?
            ORDER BY date_mapped DESC
        ''', (ticker, (datetime.now() - timedelta(days=days)).isoformat()))
        
        results = cursor.fetchall()
        conn.close()
        
        return [
            {
                'trend': row[0],
                'confidence': row[1],
                'date_mapped': row[2],
                'stock_price': row[3],
                'volume': row[4],
                'search_volume': row[5] if len(row) > 5 else 0,
                'sentiment_score': row[6] if len(row) > 6 else 0.0
            }
            for row in results
        ]

# ENHANCED FREE TREND DISCOVERY SYSTEM
class EnhancedFreeTrendDiscovery:
    def __init__(self, mapper: FreeTrendMapper):
        self.mapper = mapper
        self.pytrends = TrendReq(hl='en-US', tz=360)
        self.trend_cache = {}
        self.last_cache_update = None
        
    def discover_trending_topics(self, geo: str = 'US', limit: int = 15) -> List[str]:
        """Enhanced trending topic discovery with caching"""
        try:
            # Check cache first (refresh every 30 minutes)
            cache_key = f"trending_{geo}_{limit}"
            if (self.last_cache_update and 
                datetime.now() - self.last_cache_update < timedelta(minutes=30) and
                cache_key in self.trend_cache):
                logging.info("Using cached trending topics")
                return self.trend_cache[cache_key]
            
            # Get trending searches from multiple sources
            trending_topics = set()
            
            # Google Trends trending searches
            try:
                trending_searches = self.pytrends.trending_searches(pn=geo)
                if not trending_searches.empty:
                    trends = trending_searches[0].tolist()[:limit]
                    trending_topics.update([str(trend) for trend in trends])
                    logging.info(f"Found {len(trends)} trending searches from Google")
            except Exception as e:
                logging.warning(f"Google Trends trending searches failed: {e}")
            
            time.sleep(2)  # Rate limiting
            
            # Get top charts (daily trends)
            try:
                today_searches = self.pytrends.today_searches(pn=geo)
                if not today_searches.empty:
                    today_trends = today_searches['query'].tolist()[:10]
                    trending_topics.update(today_trends)
                    logging.info(f"Found {len(today_trends)} today searches from Google")
            except Exception as e:
                logging.warning(f"Google Trends today searches failed: {e}")
            
            time.sleep(2)  # Rate limiting
            
            # Get realtime trending searches
            try:
                realtime_trends = self.pytrends.realtime_trending_searches(pn=geo)
                if not realtime_trends.empty and 'title' in realtime_trends.columns:
                    realtime_list = realtime_trends['title'].tolist()[:10]
                    trending_topics.update(realtime_list)
                    logging.info(f"Found {len(realtime_list)} realtime trends from Google")
            except Exception as e:
                logging.warning(f"Google Trends realtime searches failed: {e}")
            
            # Convert to list and filter
            final_trends = list(trending_topics)
            
            # Filter out very short or irrelevant trends
            filtered_trends = [
                trend for trend in final_trends 
                if len(trend) > 2 and not self._is_irrelevant_trend(trend)
            ]
            
            # Limit and cache results
            result_trends = filtered_trends[:limit]
            self.trend_cache[cache_key] = result_trends
            self.last_cache_update = datetime.now()
            
            if result_trends:
                logging.info(f"Successfully discovered {len(result_trends)} trending topics")
                return result_trends
            
        except Exception as e:
            logging.error(f"Trending discovery error: {e}")
        
        # Enhanced fallback with current high-interest topics
        fallback_trends = [
            "artificial intelligence breakthrough",
            "electric vehicle sales surge",
            "streaming wars competition", 
            "social media algorithm changes",
            "gaming industry growth",
            "fitness tracker popularity",
            "digital payment adoption",
            "cloud computing demand",
            "cybersecurity threats",
            "renewable energy investments",
            "remote work technology",
            "cryptocurrency regulations",
            "metaverse development",
            "5G network expansion",
            "autonomous vehicle testing"
        ]
        
        logging.info(f"Using {len(fallback_trends)} fallback trending topics")
        return fallback_trends[:limit]
    
    def _is_irrelevant_trend(self, trend: str) -> bool:
        """Filter out irrelevant trends for stock analysis"""
        irrelevant_patterns = [
            r'^[a-zA-Z]{1,2}', # Single letters
            r'^\d+',  # Just numbers
            r'weather',  # Weather trends
            r'horoscope',  # Astrology
            r'recipe',  # Cooking
            r'celebrity gossip',  # Entertainment gossip
            r'sports score',  # Sports scores
            r'lottery',  # Gambling
        ]
        
        trend_lower = trend.lower()
        return any(re.search(pattern, trend_lower) for pattern in irrelevant_patterns)
    
    def auto_analyze_trends(self, limit: int = 8) -> List[TrendAnalysis]:
        """Enhanced automatic trend analysis with error handling"""
        trending_topics = self.discover_trending_topics(limit=limit*2)  # Get more to filter
        analyses = []
        
        print(f"🔍 Discovered {len(trending_topics)} trending topics...")
        print(f"📊 Analyzing top {limit} trends for stock connections...")
        
        successful_analyses = 0
        for i, topic in enumerate(trending_topics):
            if successful_analyses >= limit:
                break
                
            try:
                print(f"   {i+1}/{len(trending_topics)}: Analyzing '{topic}'")
                
                # Add timeout and retry logic
                analysis = self._analyze_with_retry(topic)
                
                if analysis and analysis.mapped_companies:
                    analyses.append(analysis)
                    successful_analyses += 1
                    print(f"   ✅ Found {len(analysis.mapped_companies)} company matches")
                else:
                    print(f"   ❌ No company matches found")
                
                # Rate limiting with randomization
                time.sleep(random.uniform(2, 4))
                
            except Exception as e:
                logging.error(f"Error analyzing trend '{topic}': {e}")
                print(f"   ⚠️  Analysis failed: {str(e)[:50]}...")
                continue
        
        # Sort by total confidence and trend momentum
        analyses.sort(key=lambda x: (x.total_confidence, x.growth_rate), reverse=True)
        
        print(f"✅ Successfully analyzed {len(analyses)} trends with stock connections")
        return analyses
    
    def _analyze_with_retry(self, topic: str, max_retries: int = 2) -> Optional[TrendAnalysis]:
        """Analyze trend with retry logic"""
        for attempt in range(max_retries + 1):
            try:
                analysis = self.mapper.analyze_trend(topic, use_live_data=True)
                return analysis
            except Exception as e:
                if attempt < max_retries:
                    logging.warning(f"Retry {attempt + 1} for '{topic}': {e}")
                    time.sleep(3 * (attempt + 1))  # Exponential backoff
                else:
                    logging.error(f"All retries failed for '{topic}': {e}")
                    return None
        return None
    
    def generate_discovery_report(self, analyses: List[TrendAnalysis]) -> str:
        """Generate comprehensive discovery report"""
        if not analyses:
            return "❌ No trending topics with stock connections found."
        
        report = f"""
🚀 === ENHANCED TREND DISCOVERY REPORT ===
📅 Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
🔍 Analyzed Trends: {len(analyses)}
💼 Total Company Matches: {sum(len(a.mapped_companies) for a in analyses)}

🏆 TOP TRENDING OPPORTUNITIES:
"""
        
        for i, analysis in enumerate(analyses[:5], 1):
            top_company = analysis.mapped_companies[0] if analysis.mapped_companies else None
            momentum_emoji = {
                'explosive': '🚀', 'surging': '📈', 'rising': '⬆️',
                'stable': '➡️', 'declining': '⬇️', 'falling': '📉'
            }.get(analysis.trend_momentum, '❓')
            
            report += f"""
{i}. "{analysis.trend}" {momentum_emoji}
   📊 Growth: {analysis.growth_rate:+.1f}% | 🔊 Volume: {analysis.search_volume:,}
   😊 Sentiment: {analysis.news_sentiment.title()} | 🎯 Confidence: {analysis.total_confidence:.2f}
"""
            if top_company:
                report += f"   🏢 Top Match: {top_company.ticker} - {top_company.company_name} ({top_company.confidence_score:.3f})\n"
        
        # Add summary insights
        high_confidence = [a for a in analyses if a.total_confidence > 2.5]
        positive_sentiment = [a for a in analyses if a.news_sentiment == 'positive']
        explosive_trends = [a for a in analyses if a.trend_momentum in ['explosive', 'surging']]
        
        report += f"""
📈 SUMMARY INSIGHTS:
• High Confidence Trends: {len(high_confidence)}/{len(analyses)}
• Positive Sentiment: {len(positive_sentiment)}/{len(analyses)}
• Explosive/Surging: {len(explosive_trends)}/{len(analyses)}
"""
        
        if high_confidence and positive_sentiment:
            report += "\n✅ Strong opportunities detected with high confidence and positive sentiment!"
        elif explosive_trends:
            report += "\n🔥 Explosive trend momentum detected - monitor for rapid developments!"
        
        return report

# MAIN EXECUTION - REAL TRENDS ONLY
if __name__ == "__main__":
    # Initialize the enhanced FREE mapper
    print("🚀 Initializing ENHANCED FREE Trend-to-Stock Mapper...")
    print("   📊 Expanded to 80+ companies across 15+ sectors")
    print("   🎯 Enhanced with 500+ product mappings")
    print("   📈 12-month vs 7-day trend comparison")
    print("   🤖 AI-powered sentiment analysis")
    print("   ⚡ Real-time trend discovery")
    
    mapper = FreeTrendMapper()
    discovery = EnhancedFreeTrendDiscovery(mapper)
    
    print("\n✅ System ready! Using only FREE data sources:")
    print("   - Google Trends (pytrends) - Enhanced")
    print("   - Yahoo Finance (yfinance) - Enhanced") 
    print("   - Google News RSS feeds - Multi-source")
    print("   - SQLite local database - Expanded")
    print("   - Real-time trend discovery")
    
    # REAL TRENDS ONLY - Auto-discovery mode
    print("\n🔍 === REAL-TIME TREND DISCOVERY ===")
    print("🌟 Discovering and analyzing current trending topics...")
    
    try:
        # Discover and analyze real trending topics
        auto_analyses = discovery.auto_analyze_trends(limit=6)
        
        if auto_analyses:
            # Generate discovery report
            discovery_report = discovery.generate_discovery_report(auto_analyses)
            print(discovery_report)
            
            print("\n📋 === DETAILED ANALYSIS REPORTS ===")
            
            # Generate detailed reports for top trends
            for i, analysis in enumerate(auto_analyses[:3], 1):
                print(f"\n🎯 DETAILED REPORT #{i}")
                print("=" * 70)
                detailed_report = mapper.generate_enhanced_trend_report(analysis)
                print(detailed_report)
                print("=" * 70)
            
            print(f"\n✅ Analysis complete! Found {len(auto_analyses)} trending topics with stock matches.")
            
        else:
            print("❌ No trending topics with stock connections found at this time.")
            print("🔄 Try running again in a few minutes as trends change rapidly.")
            
    except Exception as e:
        logging.error(f"Main execution error: {e}")
        print(f"❌ Error during trend discovery: {e}")
        print("🔄 Please check your internet connection and try again.")
    
    print(f"\n💾 All data saved to local SQLite database: {mapper.db_path}")
    print("📊 Database now contains enhanced trend history and performance tracking.")
    print("\n💡 To run continuously, set up a cron job or scheduled task!")
    print("🔧 For production use, consider adding API rate limiting and error recovery.")
    
    # Generate AI-powered analysis report
    print("\n🤖 Generating AI-powered analysis report...")
    try:
        from ai_report_generator import AIReportGenerator
        generator = AIReportGenerator()
        report_file = generator.generate_full_report(days=7)
        
        if report_file:
            print(f"✅ AI report generated: {report_file}")
        else:
            print("⚠️  Report generation skipped")
    except ImportError:
        print("⚠️  AI report generator not available - install python-docx")
    except Exception as e:
        print(f"⚠️  Report generation error: {e}")
    
    # Optional: Print database statistics
    try:
        conn = sqlite3.connect(mapper.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM companies")
        company_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM product_mappings")
        mapping_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM trend_history")
        history_count = cursor.fetchone()[0]
        
        conn.close()
        
        print(f"\n📈 DATABASE STATS:")
        print(f"   📊 Companies: {company_count}")
        print(f"   🔗 Product Mappings: {mapping_count}")
        print(f"   📋 Historical Records: {history_count}")
        
    except Exception as e:
        logging.warning(f"Database stats error: {e}")
        
    print("\n🎉 Enhanced Free Trend-to-Stock Mapper execution completed!")
