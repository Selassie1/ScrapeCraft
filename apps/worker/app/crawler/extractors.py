"""
Data extraction modules for emails, phones, and contact information
"""

import re
from typing import List, Dict, Set, Any
from urllib.parse import urljoin
from selectolax.parser import HTMLParser


class EmailExtractor:
    """Extract and validate email addresses from content"""
    
    def __init__(self):
        # Comprehensive email regex pattern
        self.email_pattern = re.compile(
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            re.IGNORECASE
        )
        
        # Common email obfuscation patterns
        self.obfuscated_patterns = [
            # [at] replacement
            re.compile(r'\b([A-Za-z0-9._%+-]+)\s*\[at\]\s*([A-Za-z0-9.-]+\.[A-Z|a-z]{2,})\b', re.IGNORECASE),
            # (at) replacement  
            re.compile(r'\b([A-Za-z0-9._%+-]+)\s*\(at\)\s*([A-Za-z0-9.-]+\.[A-Z|a-z]{2,})\b', re.IGNORECASE),
            # " at " replacement
            re.compile(r'\b([A-Za-z0-9._%+-]+)\s+at\s+([A-Za-z0-9.-]+\.[A-Z|a-z]{2,})\b', re.IGNORECASE),
            # [dot] replacement
            re.compile(r'\b([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+)\s*\[dot\]\s*([A-Z|a-z]{2,})\b', re.IGNORECASE),
            # (dot) replacement
            re.compile(r'\b([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+)\s*\(dot\)\s*([A-Z|a-z]{2,})\b', re.IGNORECASE),
        ]
        
        # Email domains to ignore (common false positives)
        self.ignore_domains = {
            'example.com', 'example.org', 'test.com', 'localhost',
            'domain.com', 'yoursite.com', 'website.com', 'email.com',
            'noreply.github.com', 'users.noreply.github.com'
        }
    
    def extract_from_html(self, html: str) -> List[str]:
        """Extract emails from HTML content"""
        emails = set()
        
        # Extract from plain text content
        emails.update(self._extract_from_text(html))
        
        # Extract from HTML attributes (href, data attributes, etc.)
        parser = HTMLParser(html)
        emails.update(self._extract_from_attributes(parser))
        
        # Extract from JavaScript/JSON content
        emails.update(self._extract_from_scripts(html))
        
        # Filter and validate
        return self._filter_and_validate(emails)
    
    def _extract_from_text(self, text: str) -> Set[str]:
        """Extract emails from plain text"""
        emails = set()
        
        # Direct email pattern matching
        matches = self.email_pattern.findall(text)
        emails.update(matches)
        
        # Handle obfuscated emails
        for pattern in self.obfuscated_patterns:
            matches = pattern.findall(text)
            for match in matches:
                if len(match) == 2:
                    # Reconstruct email from obfuscated parts
                    if 'at' in pattern.pattern:
                        email = f"{match[0]}@{match[1]}"
                    elif 'dot' in pattern.pattern:
                        email = f"{match[0]}.{match[1]}"
                    else:
                        continue
                    
                    if self.email_pattern.match(email):
                        emails.add(email)
        
        return emails
    
    def _extract_from_attributes(self, parser: HTMLParser) -> Set[str]:
        """Extract emails from HTML attributes"""
        emails = set()
        
        # mailto links
        for link in parser.css("a[href^='mailto:']"):
            href = link.attributes.get("href", "")
            if href.startswith("mailto:"):
                email = href[7:].split('?')[0]  # Remove query parameters
                if self.email_pattern.match(email):
                    emails.add(email)
        
        # data attributes and other custom attributes
        for element in parser.css("[data-email], [data-mail], [email]"):
            for attr in ['data-email', 'data-mail', 'email']:
                value = element.attributes.get(attr)
                if value and self.email_pattern.match(value):
                    emails.add(value)
        
        return emails
    
    def _extract_from_scripts(self, html: str) -> Set[str]:
        """Extract emails from JavaScript/JSON content"""
        emails = set()
        
        # Find script tags and extract emails from their content
        script_pattern = re.compile(r'<script[^>]*>(.*?)</script>', re.DOTALL | re.IGNORECASE)
        scripts = script_pattern.findall(html)
        
        for script in scripts:
            # Look for emails in JavaScript strings
            matches = self.email_pattern.findall(script)
            emails.update(matches)
        
        return emails
    
    def _filter_and_validate(self, emails: Set[str]) -> List[str]:
        """Filter out invalid emails and normalize"""
        valid_emails = []
        
        for email in emails:
            email = email.lower().strip()
            
            # Skip empty or malformed emails
            if not email or len(email) < 5:
                continue
            
            # Skip ignored domains
            domain = email.split('@')[1] if '@' in email else ''
            if domain in self.ignore_domains:
                continue
            
            # Additional validation
            if self._is_valid_email(email):
                valid_emails.append(email)
        
        return sorted(list(set(valid_emails)))  # Remove duplicates and sort
    
    def _is_valid_email(self, email: str) -> bool:
        """Additional email validation beyond regex"""
        try:
            local, domain = email.split('@')
            
            # Check local part
            if len(local) > 64 or len(local) < 1:
                return False
            
            # Check domain part
            if len(domain) > 253 or len(domain) < 4:
                return False
            
            # Check for consecutive dots
            if '..' in email:
                return False
            
            # Check TLD
            tld = domain.split('.')[-1]
            if len(tld) < 2:
                return False
            
            return True
        except ValueError:
            return False


class PhoneExtractor:
    """Extract and normalize phone numbers"""
    
    def __init__(self):
        # Phone number patterns (US, international)
        self.phone_patterns = [
            # US formats
            re.compile(r'\b\+?1?[-.\s]?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})\b'),
            # International format
            re.compile(r'\b\+([0-9]{1,3})[-.\s]?([0-9]{1,4})[-.\s]?([0-9]{1,4})[-.\s]?([0-9]{1,9})\b'),
            # General pattern
            re.compile(r'\b([0-9]{3,4})[-.\s]?([0-9]{3,4})[-.\s]?([0-9]{4,6})\b')
        ]
    
    def extract_from_html(self, html: str) -> List[str]:
        """Extract phone numbers from HTML"""
        phones = set()
        
        # Extract from text content
        parser = HTMLParser(html)
        text = parser.text()
        
        for pattern in self.phone_patterns:
            matches = pattern.findall(text)
            for match in matches:
                if isinstance(match, tuple):
                    # Reconstruct phone number
                    phone = ''.join(match)
                    if len(phone) >= 10:  # Minimum valid phone length
                        phones.add(self._normalize_phone(phone))
                else:
                    if len(match) >= 10:
                        phones.add(self._normalize_phone(match))
        
        # Extract from tel: links
        for link in parser.css("a[href^='tel:']"):
            href = link.attributes.get("href", "")
            if href.startswith("tel:"):
                phone = re.sub(r'[^\d+]', '', href[4:])
                if len(phone) >= 10:
                    phones.add(self._normalize_phone(phone))
        
        return sorted(list(phones))
    
    def _normalize_phone(self, phone: str) -> str:
        """Normalize phone number format"""
        # Remove all non-digit characters except +
        digits = re.sub(r'[^\d+]', '', phone)
        
        # Format US numbers
        if digits.startswith('+1'):
            digits = digits[2:]
        elif digits.startswith('1') and len(digits) == 11:
            digits = digits[1:]
        
        if len(digits) == 10:
            return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
        else:
            return digits


class ContactExtractor:
    """Extract various contact information from HTML"""
    
    def __init__(self):
        self.phone_extractor = PhoneExtractor()
        
        # Address patterns
        self.address_patterns = [
            re.compile(r'\b\d+\s+[A-Za-z\s]+(Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|Lane|Ln|Way|Court|Ct|Plaza|Pl)\b', re.IGNORECASE),
        ]
        
        # Social media patterns
        self.social_patterns = {
            'twitter': re.compile(r'twitter\.com/([A-Za-z0-9_]+)', re.IGNORECASE),
            'facebook': re.compile(r'facebook\.com/([A-Za-z0-9_.]+)', re.IGNORECASE),
            'linkedin': re.compile(r'linkedin\.com/(?:in|company)/([A-Za-z0-9-]+)', re.IGNORECASE),
            'instagram': re.compile(r'instagram\.com/([A-Za-z0-9_.]+)', re.IGNORECASE),
        }
    
    def extract_from_html(self, html: str, parser: HTMLParser = None) -> Dict[str, List[str]]:
        """Extract all contact information from HTML"""
        if parser is None:
            parser = HTMLParser(html)
        
        text_content = parser.text()
        
        return {
            'phones': self.phone_extractor.extract_from_html(html),
            'addresses': self._extract_addresses(text_content),
            'social_links': self._extract_social_links(html, parser),
        }
    
    def _extract_addresses(self, text: str) -> List[str]:
        """Extract physical addresses"""
        addresses = set()
        
        for pattern in self.address_patterns:
            matches = pattern.findall(text)
            for match in matches:
                # Clean up the address
                if isinstance(match, tuple):
                    address = ' '.join(match).strip()
                else:
                    address = match.strip()
                
                if len(address) > 10:  # Minimum reasonable address length
                    addresses.add(address)
        
        return sorted(list(addresses))
    
    def _extract_social_links(self, html: str, parser: HTMLParser) -> Dict[str, List[str]]:
        """Extract social media links"""
        social_links = {platform: [] for platform in self.social_patterns.keys()}
        
        # Extract from href attributes
        for link in parser.css("a[href]"):
            href = link.attributes.get("href", "")
            for platform, pattern in self.social_patterns.items():
                match = pattern.search(href)
                if match:
                    social_links[platform].append(href)
        
        # Extract from text content
        for platform, pattern in self.social_patterns.items():
            matches = pattern.findall(html)
            for match in matches:
                url = f"https://{platform}.com/{match}"
                if url not in social_links[platform]:
                    social_links[platform].append(url)
        
        # Remove empty lists
        return {k: v for k, v in social_links.items() if v}


class BusinessInfoExtractor:
    """Extract business-specific information"""
    
    def __init__(self):
        # Business hour patterns
        self.hours_patterns = [
            re.compile(r'(?:open|hours?|operating).*?(?:monday|mon|tuesday|tue|wednesday|wed|thursday|thu|friday|fri|saturday|sat|sunday|sun).*?(?:\d{1,2}:\d{2}|\d{1,2}\s*(?:am|pm))', re.IGNORECASE | re.DOTALL),
        ]
    
    def extract_from_html(self, html: str, parser: HTMLParser = None) -> Dict[str, Any]:
        """Extract business information"""
        if parser is None:
            parser = HTMLParser(html)
        
        return {
            'business_hours': self._extract_business_hours(parser.text()),
            'contact_forms': self._extract_contact_forms(parser),
            'schemas': self._extract_structured_data(html),
        }
    
    def _extract_business_hours(self, text: str) -> List[str]:
        """Extract business hours information"""
        hours = []
        
        for pattern in self.hours_patterns:
            matches = pattern.findall(text)
            hours.extend(matches)
        
        return hours
    
    def _extract_contact_forms(self, parser: HTMLParser) -> List[Dict[str, str]]:
        """Extract contact form information"""
        forms = []
        
        for form in parser.css("form"):
            form_info = {
                'action': form.attributes.get('action', ''),
                'method': form.attributes.get('method', 'GET').upper(),
                'fields': []
            }
            
            # Extract form fields
            for field in form.css("input[name], textarea[name], select[name]"):
                field_info = {
                    'name': field.attributes.get('name', ''),
                    'type': field.attributes.get('type', 'text'),
                    'required': 'required' in field.attributes,
                }
                form_info['fields'].append(field_info)
            
            if form_info['fields']:  # Only include forms with fields
                forms.append(form_info)
        
        return forms
    
    def _extract_structured_data(self, html: str) -> List[Dict[str, Any]]:
        """Extract JSON-LD and microdata structured information"""
        schemas = []
        
        # JSON-LD extraction
        jsonld_pattern = re.compile(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.DOTALL | re.IGNORECASE)
        matches = jsonld_pattern.findall(html)
        
        for match in matches:
            try:
                import json
                data = json.loads(match.strip())
                schemas.append({'type': 'json-ld', 'data': data})
            except json.JSONDecodeError:
                continue
        
        return schemas
