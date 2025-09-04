export function normalizeUrl(url: string): string {
  try {
    const urlObj = new URL(url);
    // Remove trailing slash from pathname
    if (urlObj.pathname.endsWith('/') && urlObj.pathname !== '/') {
      urlObj.pathname = urlObj.pathname.slice(0, -1);
    }
    // Ensure protocol is lowercase
    urlObj.protocol = urlObj.protocol.toLowerCase();
    // Ensure hostname is lowercase
    urlObj.hostname = urlObj.hostname.toLowerCase();
    return urlObj.toString();
  } catch {
    return url;
  }
}

export function extractDomain(url: string): string | null {
  try {
    const urlObj = new URL(url);
    return urlObj.hostname;
  } catch {
    return null;
  }
}

export function isSameDomain(url1: string, url2: string): boolean {
  const domain1 = extractDomain(url1);
  const domain2 = extractDomain(url2);
  return domain1 === domain2;
}

export function isSubdomain(url: string, baseDomain: string): boolean {
  const domain = extractDomain(url);
  if (!domain) return false;
  return domain.endsWith('.' + baseDomain) || domain === baseDomain;
}

export function normalizeName(name: string): string {
  return name
    .trim()
    .replace(/\s+/g, ' ') // Replace multiple spaces with single space
    .replace(/[^\w\s\-'\.]/g, '') // Remove special characters except common ones
    .toLowerCase()
    .replace(/\b\w/g, l => l.toUpperCase()); // Title case
}

export function normalizeAddress(address: string): string {
  return address
    .trim()
    .replace(/\s+/g, ' ') // Replace multiple spaces with single space
    .replace(/[^\w\s\-'\.\,]/g, '') // Remove special characters except common ones
    .toLowerCase()
    .replace(/\b\w/g, l => l.toUpperCase()); // Title case
}

export function generateSlug(text: string): string {
  return text
    .toLowerCase()
    .trim()
    .replace(/[^\w\s-]/g, '') // Remove special characters
    .replace(/\s+/g, '-') // Replace spaces with hyphens
    .replace(/-+/g, '-') // Replace multiple hyphens with single
    .replace(/^-|-$/g, ''); // Remove leading/trailing hyphens
}

export function truncateText(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength - 3) + '...';
}

