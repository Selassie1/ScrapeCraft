"""
Robots.txt parsing and compliance checking
"""

import asyncio
from typing import Dict, Optional, List, Set
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
import httpx
import time


class RobotsChecker:
    """Handle robots.txt fetching, parsing, and compliance checking"""
    
    def __init__(self, cache_ttl: int = 3600):
        self.cache: Dict[str, Dict] = {}
        self.cache_ttl = cache_ttl
        self.user_agent = "ScrapeCraft/1.0"
        
        # Create HTTP client for fetching robots.txt
        self.http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(10.0),
            headers={"User-Agent": self.user_agent}
        )
    
    async def can_crawl(self, url: str) -> bool:
        """
        Check if URL can be crawled according to robots.txt
        
        Args:
            url: URL to check
            
        Returns:
            True if crawling is allowed, False otherwise
        """
        try:
            domain = self._get_domain(url)
            robots_data = await self._get_robots_data(domain)
            
            if not robots_data or not robots_data.get('parser'):
                # If no robots.txt or parsing failed, allow crawling
                return True
            
            parser = robots_data['parser']
            path = urlparse(url).path or '/'
            
            return parser.can_fetch(self.user_agent, path)
            
        except Exception:
            # On any error, allow crawling (fail open)
            return True
    
    async def get_crawl_delay(self, url: str) -> float:
        """
        Get crawl delay from robots.txt
        
        Args:
            url: URL to check
            
        Returns:
            Crawl delay in seconds, or 0 if not specified
        """
        try:
            domain = self._get_domain(url)
            robots_data = await self._get_robots_data(domain)
            
            if not robots_data or not robots_data.get('parser'):
                return 0.0
            
            parser = robots_data['parser']
            delay = parser.crawl_delay(self.user_agent)
            
            return float(delay) if delay is not None else 0.0
            
        except Exception:
            return 0.0
    
    async def get_sitemaps(self, url: str) -> List[str]:
        """
        Get sitemap URLs from robots.txt
        
        Args:
            url: URL to check
            
        Returns:
            List of sitemap URLs
        """
        try:
            domain = self._get_domain(url)
            robots_data = await self._get_robots_data(domain)
            
            if not robots_data or not robots_data.get('sitemaps'):
                return []
            
            return robots_data['sitemaps']
            
        except Exception:
            return []
    
    async def _get_robots_data(self, domain: str) -> Optional[Dict]:
        """
        Get robots.txt data for domain (with caching)
        
        Args:
            domain: Domain to fetch robots.txt for
            
        Returns:
            Dict with parser and metadata, or None if unavailable
        """
        # Check cache first
        if domain in self.cache:
            cache_entry = self.cache[domain]
            if time.time() - cache_entry['timestamp'] < self.cache_ttl:
                return cache_entry
        
        # Fetch and parse robots.txt
        robots_data = await self._fetch_and_parse_robots(domain)
        
        # Cache result
        if robots_data:
            robots_data['timestamp'] = time.time()
            self.cache[domain] = robots_data
        
        return robots_data
    
    async def _fetch_and_parse_robots(self, domain: str) -> Optional[Dict]:
        """
        Fetch and parse robots.txt from domain
        
        Args:
            domain: Domain to fetch from
            
        Returns:
            Dict with parsed data or None if unavailable
        """
        robots_url = f"https://{domain}/robots.txt"
        
        try:
            response = await self.http_client.get(robots_url)
            
            if response.status_code != 200:
                return None
            
            robots_content = response.text
            
            # Parse with urllib.robotparser
            parser = RobotFileParser()
            parser.set_url(robots_url)
            parser.read()
            
            # Parse content manually to extract additional info
            sitemaps = self._extract_sitemaps(robots_content)
            
            return {
                'parser': parser,
                'content': robots_content,
                'sitemaps': sitemaps,
                'url': robots_url,
                'status_code': response.status_code
            }
            
        except Exception as e:
            return None
    
    def _extract_sitemaps(self, robots_content: str) -> List[str]:
        """Extract sitemap URLs from robots.txt content"""
        sitemaps = []
        
        for line in robots_content.split('\n'):
            line = line.strip()
            if line.lower().startswith('sitemap:'):
                sitemap_url = line[8:].strip()
                if sitemap_url:
                    sitemaps.append(sitemap_url)
        
        return sitemaps
    
    def _get_domain(self, url: str) -> str:
        """Extract domain from URL"""
        return urlparse(url).netloc
    
    async def close(self):
        """Close HTTP client"""
        await self.http_client.aclose()


class SitemapParser:
    """Parse and process XML sitemaps"""
    
    def __init__(self):
        self.http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0),
            headers={"User-Agent": "ScrapeCraft/1.0"}
        )
    
    async def get_urls_from_sitemap(self, sitemap_url: str, max_urls: int = 1000) -> List[str]:
        """
        Extract URLs from sitemap
        
        Args:
            sitemap_url: URL of sitemap to parse
            max_urls: Maximum number of URLs to return
            
        Returns:
            List of URLs found in sitemap
        """
        try:
            response = await self.http_client.get(sitemap_url)
            
            if response.status_code != 200:
                return []
            
            content = response.text
            
            # Check if it's a sitemap index
            if '<sitemapindex' in content:
                return await self._parse_sitemap_index(content, max_urls)
            else:
                return await self._parse_sitemap(content, max_urls)
                
        except Exception:
            return []
    
    async def _parse_sitemap_index(self, content: str, max_urls: int) -> List[str]:
        """Parse sitemap index file"""
        urls = []
        
        # Extract sitemap URLs from index
        import re
        sitemap_pattern = re.compile(r'<loc>(.*?)</loc>', re.IGNORECASE)
        sitemap_urls = sitemap_pattern.findall(content)
        
        # Process each sitemap
        for sitemap_url in sitemap_urls[:10]:  # Limit to 10 sitemaps
            if len(urls) >= max_urls:
                break
                
            sitemap_urls_from_file = await self.get_urls_from_sitemap(
                sitemap_url, 
                max_urls - len(urls)
            )
            urls.extend(sitemap_urls_from_file)
        
        return urls[:max_urls]
    
    async def _parse_sitemap(self, content: str, max_urls: int) -> List[str]:
        """Parse regular sitemap file"""
        import re
        
        # Extract URLs using regex (simple XML parsing)
        url_pattern = re.compile(r'<loc>(.*?)</loc>', re.IGNORECASE)
        urls = url_pattern.findall(content)
        
        # Filter and validate URLs
        valid_urls = []
        for url in urls[:max_urls]:
            url = url.strip()
            if url and self._is_valid_url(url):
                valid_urls.append(url)
        
        return valid_urls
    
    def _is_valid_url(self, url: str) -> bool:
        """Basic URL validation"""
        try:
            parsed = urlparse(url)
            return parsed.scheme in ['http', 'https'] and parsed.netloc
        except Exception:
            return False
    
    async def close(self):
        """Close HTTP client"""
        await self.http_client.aclose()
