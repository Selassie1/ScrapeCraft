"""
Core crawling engine for ScrapeCraft
"""

import asyncio
import re
import time
from typing import Dict, List, Set, Optional, Any, Tuple
from urllib.parse import urljoin, urlparse, parse_qs
from dataclasses import dataclass
from datetime import datetime, timedelta

import httpx
from playwright.async_api import async_playwright, Browser, Page
from selectolax.parser import HTMLParser
import dns.resolver

from .extractors import EmailExtractor, ContactExtractor
from .robots import RobotsChecker
from .url_utils import URLNormalizer, URLValidator


@dataclass
class CrawlConfig:
    """Configuration for crawling job"""
    max_pages: int = 100
    max_depth: int = 5
    respect_robots: bool = True
    include_subdomains: bool = False
    rate_limit_delay: float = 2.0
    request_timeout: int = 30
    max_retries: int = 3
    use_javascript: bool = False
    concurrent_requests: int = 3


@dataclass
class CrawlResult:
    """Result of crawling a single page"""
    url: str
    status_code: int
    success: bool
    error: Optional[str] = None
    extracted_data: Dict[str, Any] = None
    discovered_urls: List[str] = None
    crawl_time: float = 0.0
    content_type: str = ""
    is_javascript_required: bool = False


class CrawlerEngine:
    """Main crawler engine that orchestrates the crawling process"""
    
    def __init__(self, config: CrawlConfig):
        self.config = config
        self.url_validator = URLValidator()
        self.url_normalizer = URLNormalizer()
        self.email_extractor = EmailExtractor()
        self.contact_extractor = ContactExtractor()
        self.robots_checker = RobotsChecker()
        
        # State tracking
        self.crawled_urls: Set[str] = set()
        self.discovered_urls: Set[str] = set()
        self.robots_cache: Dict[str, Any] = {}
        
        # HTTP client
        self.http_client: Optional[httpx.AsyncClient] = None
        self.browser: Optional[Browser] = None
        
        # Statistics
        self.stats = {
            "pages_crawled": 0,
            "pages_failed": 0,
            "emails_found": 0,
            "start_time": None,
            "last_request_time": 0
        }
    
    async def __aenter__(self):
        """Async context manager entry"""
        await self.start()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.stop()
    
    async def start(self):
        """Initialize crawler resources"""
        # Create HTTP client
        self.http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.config.request_timeout),
            follow_redirects=True,
            headers={
                "User-Agent": "ScrapeCraft/1.0 (+https://scrapecraft.com/bot)"
            }
        )
        
        # Initialize Playwright if JavaScript is needed
        if self.config.use_javascript:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=True,
                args=['--no-sandbox', '--disable-dev-shm-usage']
            )
        
        self.stats["start_time"] = time.time()
    
    async def stop(self):
        """Clean up crawler resources"""
        if self.http_client:
            await self.http_client.aclose()
        
        if self.browser:
            await self.browser.close()
            if hasattr(self, 'playwright'):
                await self.playwright.stop()
    
    async def crawl_website(self, start_url: str, job_id: str) -> Dict[str, Any]:
        """
        Main crawling function for a website
        
        Args:
            start_url: The starting URL to crawl
            job_id: Unique identifier for the crawling job
            
        Returns:
            Dict containing crawl results and statistics
        """
        # Normalize and validate start URL
        start_url = self.url_normalizer.normalize(start_url)
        if not self.url_validator.is_valid(start_url):
            raise ValueError(f"Invalid start URL: {start_url}")
        
        # Get domain info
        domain = urlparse(start_url).netloc
        
        # Check robots.txt if required
        if self.config.respect_robots:
            robots_allowed = await self.robots_checker.can_crawl(start_url)
            if not robots_allowed:
                raise ValueError(f"Robots.txt disallows crawling: {start_url}")
        
        # Initialize crawl queue with start URL
        crawl_queue = [(start_url, 0)]  # (url, depth)
        self.discovered_urls.add(start_url)
        
        results = []
        
        # Process URLs in BFS order
        while crawl_queue and len(results) < self.config.max_pages:
            # Process multiple URLs concurrently
            batch_size = min(self.config.concurrent_requests, len(crawl_queue))
            current_batch = crawl_queue[:batch_size]
            crawl_queue = crawl_queue[batch_size:]
            
            # Crawl batch concurrently
            batch_tasks = [
                self.crawl_page(url, depth, domain, job_id)
                for url, depth in current_batch
            ]
            
            batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
            
            for i, result in enumerate(batch_results):
                if isinstance(result, Exception):
                    # Handle failed crawl
                    url, depth = current_batch[i]
                    failed_result = CrawlResult(
                        url=url,
                        status_code=0,
                        success=False,
                        error=str(result)
                    )
                    results.append(failed_result)
                    self.stats["pages_failed"] += 1
                else:
                    results.append(result)
                    
                    if result.success and result.discovered_urls:
                        # Add newly discovered URLs to queue
                        current_url, current_depth = current_batch[i]
                        if current_depth < self.config.max_depth:
                            new_urls = self._filter_discovered_urls(
                                result.discovered_urls, domain
                            )
                            for new_url in new_urls:
                                if new_url not in self.discovered_urls:
                                    crawl_queue.append((new_url, current_depth + 1))
                                    self.discovered_urls.add(new_url)
            
            # Rate limiting delay
            if crawl_queue:  # Only delay if there are more URLs to process
                await asyncio.sleep(self.config.rate_limit_delay)
        
        # Compile final statistics
        final_stats = {
            **self.stats,
            "total_pages": len(results),
            "successful_pages": len([r for r in results if r.success]),
            "failed_pages": len([r for r in results if not r.success]),
            "total_emails": sum(len(r.extracted_data.get("emails", [])) for r in results if r.extracted_data),
            "crawl_duration": time.time() - self.stats["start_time"],
            "discovered_urls_count": len(self.discovered_urls)
        }
        
        return {
            "results": results,
            "statistics": final_stats,
            "domain": domain
        }
    
    async def crawl_page(self, url: str, depth: int, domain: str, job_id: str) -> CrawlResult:
        """
        Crawl a single page and extract data
        
        Args:
            url: URL to crawl
            depth: Current crawl depth
            domain: Main domain being crawled
            job_id: Job identifier
            
        Returns:
            CrawlResult with extracted data
        """
        start_time = time.time()
        
        # Rate limiting
        time_since_last = time.time() - self.stats["last_request_time"]
        if time_since_last < self.config.rate_limit_delay:
            await asyncio.sleep(self.config.rate_limit_delay - time_since_last)
        
        self.stats["last_request_time"] = time.time()
        
        # Check robots.txt for this specific URL
        if self.config.respect_robots:
            if not await self.robots_checker.can_crawl(url):
                return CrawlResult(
                    url=url,
                    status_code=403,
                    success=False,
                    error="Blocked by robots.txt"
                )
        
        try:
            # Try HTTP request first (faster)
            result = await self._crawl_with_http(url)
            
            # If HTTP fails or JavaScript is detected, try with browser
            if (not result.success and self.config.use_javascript) or result.is_javascript_required:
                result = await self._crawl_with_browser(url)
            
            # Extract data if successful
            if result.success and result.extracted_data:
                # Count extracted emails
                emails = result.extracted_data.get("emails", [])
                self.stats["emails_found"] += len(emails)
            
            result.crawl_time = time.time() - start_time
            self.stats["pages_crawled"] += 1
            
            return result
            
        except Exception as e:
            self.stats["pages_failed"] += 1
            return CrawlResult(
                url=url,
                status_code=0,
                success=False,
                error=str(e),
                crawl_time=time.time() - start_time
            )
    
    async def _crawl_with_http(self, url: str) -> CrawlResult:
        """Crawl page using HTTP client (faster, no JavaScript)"""
        try:
            response = await self.http_client.get(url)
            
            # Check content type
            content_type = response.headers.get("content-type", "").lower()
            if not content_type.startswith("text/html"):
                return CrawlResult(
                    url=url,
                    status_code=response.status_code,
                    success=False,
                    error=f"Non-HTML content type: {content_type}",
                    content_type=content_type
                )
            
            html_content = response.text
            
            # Check if JavaScript is required
            is_js_required = self._detect_javascript_requirement(html_content)
            
            # Extract data
            extracted_data = await self._extract_data_from_html(html_content, url)
            discovered_urls = self._extract_urls_from_html(html_content, url)
            
            return CrawlResult(
                url=url,
                status_code=response.status_code,
                success=True,
                extracted_data=extracted_data,
                discovered_urls=discovered_urls,
                content_type=content_type,
                is_javascript_required=is_js_required
            )
            
        except httpx.TimeoutException:
            return CrawlResult(
                url=url,
                status_code=0,
                success=False,
                error="Request timeout"
            )
        except Exception as e:
            return CrawlResult(
                url=url,
                status_code=0,
                success=False,
                error=str(e)
            )
    
    async def _crawl_with_browser(self, url: str) -> CrawlResult:
        """Crawl page using Playwright browser (slower, handles JavaScript)"""
        if not self.browser:
            return CrawlResult(
                url=url,
                status_code=0,
                success=False,
                error="Browser not available"
            )
        
        page = None
        try:
            page = await self.browser.new_page()
            
            # Navigate to page
            response = await page.goto(url, wait_until="networkidle")
            
            if not response:
                return CrawlResult(
                    url=url,
                    status_code=0,
                    success=False,
                    error="Failed to load page"
                )
            
            # Wait for potential JavaScript execution
            await page.wait_for_timeout(2000)
            
            # Get content
            html_content = await page.content()
            
            # Extract data
            extracted_data = await self._extract_data_from_html(html_content, url)
            discovered_urls = self._extract_urls_from_html(html_content, url)
            
            return CrawlResult(
                url=url,
                status_code=response.status,
                success=True,
                extracted_data=extracted_data,
                discovered_urls=discovered_urls,
                content_type="text/html"
            )
            
        except Exception as e:
            return CrawlResult(
                url=url,
                status_code=0,
                success=False,
                error=str(e)
            )
        finally:
            if page:
                await page.close()
    
    def _detect_javascript_requirement(self, html: str) -> bool:
        """Detect if page requires JavaScript to render content"""
        # Simple heuristics to detect JavaScript dependency
        js_indicators = [
            r'<script[^>]*src=[^>]*>',
            r'document\.createElement',
            r'window\.onload',
            r'$(document)\.ready',
            r'React\.',
            r'Vue\.',
            r'Angular\.'
        ]
        
        for pattern in js_indicators:
            if re.search(pattern, html, re.IGNORECASE):
                return True
        
        return False
    
    async def _extract_data_from_html(self, html: str, url: str) -> Dict[str, Any]:
        """Extract structured data from HTML content"""
        parser = HTMLParser(html)
        
        # Extract emails
        emails = self.email_extractor.extract_from_html(html)
        
        # Extract contact information
        contact_info = self.contact_extractor.extract_from_html(html, parser)
        
        # Basic page information
        title = ""
        title_tag = parser.css_first("title")
        if title_tag:
            title = title_tag.text().strip()
        
        # Meta description
        description = ""
        meta_desc = parser.css_first("meta[name='description']")
        if meta_desc:
            description = meta_desc.attributes.get("content", "").strip()
        
        return {
            "url": url,
            "title": title,
            "description": description,
            "emails": emails,
            "phones": contact_info.get("phones", []),
            "addresses": contact_info.get("addresses", []),
            "social_links": contact_info.get("social_links", []),
            "extracted_at": datetime.utcnow().isoformat(),
            "text_content": self._extract_text_content(parser)[:1000]  # First 1000 chars
        }
    
    def _extract_urls_from_html(self, html: str, base_url: str) -> List[str]:
        """Extract and normalize URLs from HTML content"""
        parser = HTMLParser(html)
        urls = []
        
        # Extract from href attributes
        for link in parser.css("a[href]"):
            href = link.attributes.get("href")
            if href:
                absolute_url = urljoin(base_url, href)
                normalized_url = self.url_normalizer.normalize(absolute_url)
                if self.url_validator.is_valid(normalized_url):
                    urls.append(normalized_url)
        
        return list(set(urls))  # Remove duplicates
    
    def _extract_text_content(self, parser: HTMLParser) -> str:
        """Extract clean text content from HTML"""
        # Remove script and style elements
        for element in parser.css("script, style, nav, footer, header"):
            element.decompose()
        
        # Get text content
        text_elements = parser.css("p, div, span, h1, h2, h3, h4, h5, h6")
        text_content = " ".join([elem.text().strip() for elem in text_elements if elem.text().strip()])
        
        return re.sub(r'\s+', ' ', text_content).strip()
    
    def _filter_discovered_urls(self, urls: List[str], domain: str) -> List[str]:
        """Filter discovered URLs based on crawling rules"""
        filtered = []
        
        for url in urls:
            parsed = urlparse(url)
            
            # Check domain restrictions
            if not self.config.include_subdomains:
                if parsed.netloc != domain:
                    continue
            else:
                if not (parsed.netloc == domain or parsed.netloc.endswith(f".{domain}")):
                    continue
            
            # Skip certain file types
            if re.search(r'\.(pdf|doc|docx|xls|xlsx|ppt|pptx|zip|rar|tar|gz|jpg|jpeg|png|gif|svg|mp4|mp3|avi)$', 
                        parsed.path, re.IGNORECASE):
                continue
            
            # Skip URLs with certain query parameters (pagination, tracking, etc.)
            query_params = parse_qs(parsed.query)
            skip_params = ['page', 'p', 'offset', 'utm_', 'fb_', 'gclid']
            if any(param in str(query_params) for param in skip_params):
                continue
            
            filtered.append(url)
        
        return filtered
