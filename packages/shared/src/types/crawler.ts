export interface CrawlConfig {
  max_pages: number;
  respect_robots: boolean;
  include_subdomains: boolean;
  rate_limit_rps: number;
  max_concurrency: number;
  timeout: number;
  retry_attempts: number;
  user_agent: string;
}

export interface CrawlTarget {
  url: string;
  priority: number;
  discovered_at: Date;
  source_page?: string;
}

export interface CrawlResult {
  url: string;
  status_code: number;
  content_type: string;
  content_length: number;
  extracted_data: ExtractedData;
  crawl_time: number;
  error?: string;
}

export interface RobotsTxtInfo {
  allowed: boolean;
  crawl_delay?: number;
  disallowed_paths: string[];
  sitemap_urls: string[];
  user_agent: string;
}

export interface SitemapInfo {
  url: string;
  last_modified?: Date;
  urls: string[];
  priority?: number;
}

