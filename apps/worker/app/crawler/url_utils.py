"""
URL normalization, validation, and utility functions
"""

import re
from typing import Set, Optional
from urllib.parse import urlparse, urljoin, parse_qs, urlencode, urlunparse
import dns.resolver


class URLNormalizer:
    """Normalize URLs for consistent processing and deduplication"""
    
    def __init__(self):
        # Parameters to remove during normalization
        self.strip_params = {
            # Analytics and tracking
            'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
            'gclid', 'fbclid', 'mc_cid', 'mc_eid', '_ga', '_gl',
            
            # Session and cache busting
            'sessionid', 'sid', 'PHPSESSID', 'jsessionid', '_t', 'v', 'ver',
            'timestamp', 'cache', 'cb', '_',
            
            # Social media
            'ref', 'source', 'medium', 'campaign',
            
            # Common pagination/sorting that we want to dedupe
            'sort', 'order', 'view', 'display', 'limit'
        }
        
        # File extensions to normalize
        self.strip_fragments = True
        self.lowercase_scheme_netloc = True
    
    def normalize(self, url: str) -> str:
        """
        Normalize URL for consistent processing
        
        Args:
            url: Raw URL to normalize
            
        Returns:
            Normalized URL string
        """
        try:
            # Parse URL
            parsed = urlparse(url.strip())
            
            # Normalize scheme and netloc
            scheme = parsed.scheme.lower() if self.lowercase_scheme_netloc else parsed.scheme
            netloc = parsed.netloc.lower() if self.lowercase_scheme_netloc else parsed.netloc
            
            # Remove default ports
            if ':80' in netloc and scheme == 'http':
                netloc = netloc.replace(':80', '')
            elif ':443' in netloc and scheme == 'https':
                netloc = netloc.replace(':443', '')
            
            # Normalize path
            path = self._normalize_path(parsed.path)
            
            # Clean query parameters
            query = self._normalize_query(parsed.query)
            
            # Remove fragment if configured
            fragment = '' if self.strip_fragments else parsed.fragment
            
            # Reconstruct URL
            normalized = urlunparse((
                scheme, netloc, path, parsed.params, query, fragment
            ))
            
            return normalized
            
        except Exception:
            # Return original URL if normalization fails
            return url
    
    def _normalize_path(self, path: str) -> str:
        """Normalize URL path component"""
        if not path:
            return '/'
        
        # Ensure path starts with /
        if not path.startswith('/'):
            path = '/' + path
        
        # Remove consecutive slashes
        path = re.sub(r'/+', '/', path)
        
        # Remove trailing slash except for root
        if len(path) > 1 and path.endswith('/'):
            path = path[:-1]
        
        return path
    
    def _normalize_query(self, query: str) -> str:
        """Normalize query parameters"""
        if not query:
            return ''
        
        try:
            # Parse query parameters
            params = parse_qs(query, keep_blank_values=False)
            
            # Remove unwanted parameters
            filtered_params = {
                k: v for k, v in params.items() 
                if k.lower() not in self.strip_params
            }
            
            # Sort parameters for consistency
            sorted_params = sorted(filtered_params.items())
            
            # Rebuild query string
            return urlencode(sorted_params, doseq=True)
            
        except Exception:
            return query


class URLValidator:
    """Validate URLs for crawling suitability"""
    
    def __init__(self):
        # Allowed schemes
        self.allowed_schemes = {'http', 'https'}
        
        # File extensions to skip
        self.skip_extensions = {
            # Documents
            'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'odt', 'ods', 'odp',
            
            # Archives
            'zip', 'rar', 'tar', 'gz', 'bz2', '7z',
            
            # Media files
            'jpg', 'jpeg', 'png', 'gif', 'svg', 'webp', 'ico',
            'mp4', 'mp3', 'avi', 'mov', 'wmv', 'flv', 'wav', 'ogg',
            
            # Application files
            'exe', 'dmg', 'pkg', 'deb', 'rpm', 'msi',
            
            # Data files
            'csv', 'json', 'xml', 'rss', 'atom',
            
            # Style/script files (if accessed directly)
            'css', 'js', 'map'
        }
        
        # Patterns to skip
        self.skip_patterns = [
            # Common non-content paths
            r'/api/',
            r'/admin/',
            r'/wp-admin/',
            r'/wp-content/',
            r'/assets/',
            r'/static/',
            r'/media/',
            r'/uploads/',
            r'/download/',
            r'/downloads/',
            
            # Social/sharing URLs
            r'/share',
            r'/print',
            r'/email',
            
            # Authentication
            r'/login',
            r'/register',
            r'/signup',
            r'/logout',
            r'/password',
            
            # Calendars and feeds
            r'/calendar',
            r'/feed',
            r'/rss',
            r'\.ics$',
            
            # Common tracking/analytics
            r'/track',
            r'/analytics',
            r'/pixel',
        ]
        
        self.compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in self.skip_patterns]
    
    def is_valid(self, url: str) -> bool:
        """
        Check if URL is valid for crawling
        
        Args:
            url: URL to validate
            
        Returns:
            True if URL should be crawled, False otherwise
        """
        try:
            parsed = urlparse(url)
            
            # Check scheme
            if parsed.scheme not in self.allowed_schemes:
                return False
            
            # Check netloc (domain)
            if not parsed.netloc:
                return False
            
            # Check for file extensions
            path = parsed.path.lower()
            if self._has_skip_extension(path):
                return False
            
            # Check skip patterns
            if self._matches_skip_pattern(url):
                return False
            
            # Check URL length (reasonable limit)
            if len(url) > 2000:
                return False
            
            return True
            
        except Exception:
            return False
    
    def _has_skip_extension(self, path: str) -> bool:
        """Check if path has a file extension we should skip"""
        if '.' not in path:
            return False
        
        # Get extension after last dot
        extension = path.split('.')[-1]
        return extension in self.skip_extensions
    
    def _matches_skip_pattern(self, url: str) -> bool:
        """Check if URL matches any skip pattern"""
        for pattern in self.compiled_patterns:
            if pattern.search(url):
                return True
        return False


class URLDeduplicator:
    """Handle URL deduplication with fuzzy matching"""
    
    def __init__(self, max_cache_size: int = 10000):
        self.seen_urls: Set[str] = set()
        self.max_cache_size = max_cache_size
        self.normalizer = URLNormalizer()
    
    def is_duplicate(self, url: str) -> bool:
        """
        Check if URL has been seen before (after normalization)
        
        Args:
            url: URL to check
            
        Returns:
            True if URL is a duplicate, False if it's new
        """
        normalized = self.normalizer.normalize(url)
        
        if normalized in self.seen_urls:
            return True
        
        # Add to seen set
        self.seen_urls.add(normalized)
        
        # Prevent memory issues by limiting cache size
        if len(self.seen_urls) > self.max_cache_size:
            # Remove oldest 20% of URLs (simple approach)
            urls_to_remove = list(self.seen_urls)[:int(self.max_cache_size * 0.2)]
            for url_to_remove in urls_to_remove:
                self.seen_urls.discard(url_to_remove)
        
        return False
    
    def add_url(self, url: str) -> None:
        """Add URL to seen set without checking for duplicates"""
        normalized = self.normalizer.normalize(url)
        self.seen_urls.add(normalized)
    
    def clear(self) -> None:
        """Clear all seen URLs"""
        self.seen_urls.clear()
    
    def size(self) -> int:
        """Get number of unique URLs seen"""
        return len(self.seen_urls)


class DomainValidator:
    """Validate domains and check DNS resolution"""
    
    def __init__(self):
        self.dns_cache = {}
    
    def is_resolvable(self, domain: str) -> bool:
        """
        Check if domain resolves to an IP address
        
        Args:
            domain: Domain name to check
            
        Returns:
            True if domain resolves, False otherwise
        """
        if domain in self.dns_cache:
            return self.dns_cache[domain]
        
        try:
            # Try to resolve A record
            dns.resolver.resolve(domain, 'A')
            self.dns_cache[domain] = True
            return True
        except Exception:
            try:
                # Try AAAA record (IPv6)
                dns.resolver.resolve(domain, 'AAAA')
                self.dns_cache[domain] = True
                return True
            except Exception:
                self.dns_cache[domain] = False
                return False
    
    def get_domain_info(self, url: str) -> Optional[dict]:
        """
        Get domain information for URL
        
        Args:
            url: URL to analyze
            
        Returns:
            Dict with domain info or None if invalid
        """
        try:
            parsed = urlparse(url)
            domain = parsed.netloc
            
            # Remove port if present
            if ':' in domain:
                domain = domain.split(':')[0]
            
            return {
                'domain': domain,
                'subdomain': self._get_subdomain(domain),
                'root_domain': self._get_root_domain(domain),
                'is_resolvable': self.is_resolvable(domain)
            }
            
        except Exception:
            return None
    
    def _get_subdomain(self, domain: str) -> Optional[str]:
        """Extract subdomain from domain"""
        parts = domain.split('.')
        if len(parts) > 2:
            return '.'.join(parts[:-2])
        return None
    
    def _get_root_domain(self, domain: str) -> str:
        """Extract root domain (last two parts)"""
        parts = domain.split('.')
        if len(parts) >= 2:
            return '.'.join(parts[-2:])
        return domain
