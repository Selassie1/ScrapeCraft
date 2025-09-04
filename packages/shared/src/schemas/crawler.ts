import { z } from 'zod';

export const CrawlConfigSchema = z.object({
  max_pages: z.number().min(1).max(10000),
  respect_robots: z.boolean(),
  include_subdomains: z.boolean(),
  rate_limit_rps: z.number().min(0.1).max(10),
  max_concurrency: z.number().min(1).max(20),
  timeout: z.number().min(5).max(300),
  retry_attempts: z.number().min(0).max(5),
  user_agent: z.string(),
});

export const CrawlTargetSchema = z.object({
  url: z.string().url('Invalid URL format'),
  priority: z.number().min(0).max(10),
  discovered_at: z.date(),
  source_page: z.string().url('Invalid source page URL format').optional(),
});

export const CrawlResultSchema = z.object({
  url: z.string().url('Invalid URL format'),
  status_code: z.number().min(100).max(599),
  content_type: z.string(),
  content_length: z.number().min(0),
  extracted_data: z.record(z.any()), // Will be validated separately
  crawl_time: z.number().min(0),
  error: z.string().optional(),
});

export const RobotsTxtInfoSchema = z.object({
  allowed: z.boolean(),
  crawl_delay: z.number().min(0).optional(),
  disallowed_paths: z.array(z.string()),
  sitemap_urls: z.array(z.string().url('Invalid sitemap URL format')),
  user_agent: z.string(),
});

export const SitemapInfoSchema = z.object({
  url: z.string().url('Invalid sitemap URL format'),
  last_modified: z.date().optional(),
  urls: z.array(z.string().url('Invalid URL format')),
  priority: z.number().min(0).max(1).optional(),
});

