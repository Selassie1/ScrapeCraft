import { z } from 'zod';
import { JobStatus, JobFailureReason } from '../types/job';

export const JobStatusSchema = z.nativeEnum(JobStatus);
export const JobFailureReasonSchema = z.nativeEnum(JobFailureReason);

export const JobCreateRequestSchema = z.object({
  url: z.string().url('Invalid URL format'),
  max_pages: z.number().min(1).max(10000).optional().default(200),
  respect_robots: z.boolean().optional().default(true),
  include_subdomains: z.boolean().optional().default(false),
});

export const JobCreateResponseSchema = z.object({
  job_id: z.string().uuid('Invalid job ID format'),
});

export const JobProgressSchema = z.object({
  job_id: z.string().uuid('Invalid job ID format'),
  status: JobStatusSchema,
  pages_crawled: z.number().min(0),
  rows_found: z.number().min(0),
  progress_percentage: z.number().min(0).max(100),
  estimated_time_remaining: z.number().optional(),
});

export const JobErrorSchema = z.object({
  job_id: z.string().uuid('Invalid job ID format'),
  error: z.string(),
  details: z.record(z.any()).optional(),
});

export const JobEventSchema = z.discriminatedUnion('type', [
  z.object({
    type: z.literal('progress'),
    data: JobProgressSchema,
    timestamp: z.date(),
  }),
  z.object({
    type: z.literal('done'),
    data: JobProgressSchema,
    timestamp: z.date(),
  }),
  z.object({
    type: z.literal('error'),
    data: JobErrorSchema,
    timestamp: z.date(),
  }),
]);

export const JobSchema = z.object({
  id: z.string().uuid('Invalid job ID format'),
  url: z.string().url('Invalid URL format'),
  status: JobStatusSchema,
  created_at: z.date(),
  finished_at: z.date().optional(),
  pages_crawled: z.number().min(0),
  rows_found: z.number().min(0),
  fail_reason: JobFailureReasonSchema.optional(),
  max_pages: z.number().min(1).max(10000).optional(),
  respect_robots: z.boolean(),
  include_subdomains: z.boolean(),
});

