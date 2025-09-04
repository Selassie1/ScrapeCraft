export enum JobStatus {
  PENDING = 'pending',
  QUEUED = 'queued',
  RUNNING = 'running',
  COMPLETED = 'completed',
  FAILED = 'failed',
  CANCELLED = 'cancelled'
}

export enum JobFailureReason {
  ROBOTS_DISALLOWED = 'robots_disallowed',
  LOGIN_WALL = 'login_wall',
  CAPTCHA = 'captcha',
  RATE_LIMITED = 'rate_limited',
  TIMEOUT = 'timeout',
  NETWORK_ERROR = 'network_error',
  PARSING_ERROR = 'parsing_error',
  UNKNOWN = 'unknown'
}

export interface Job {
  id: string;
  url: string;
  status: JobStatus;
  created_at: Date;
  finished_at?: Date;
  pages_crawled: number;
  rows_found: number;
  fail_reason?: JobFailureReason;
  max_pages?: number;
  respect_robots: boolean;
  include_subdomains: boolean;
}

export interface JobCreateRequest {
  url: string;
  max_pages?: number;
  respect_robots?: boolean;
  include_subdomains?: boolean;
}

export interface JobCreateResponse {
  job_id: string;
}

export interface JobProgress {
  job_id: string;
  status: JobStatus;
  pages_crawled: number;
  rows_found: number;
  progress_percentage: number;
  estimated_time_remaining?: number;
}

export interface JobEvent {
  type: 'progress' | 'done' | 'error';
  data: JobProgress | JobError;
  timestamp: Date;
}

export interface JobError {
  job_id: string;
  error: string;
  details?: Record<string, any>;
}

