import { z } from 'zod';

export const ExtractedRowSchema = z.object({
  id: z.string().uuid('Invalid row ID format'),
  job_id: z.string().uuid('Invalid job ID format'),
  page_url: z.string().url('Invalid page URL format'),
  contact_url: z.string().url('Invalid contact URL format').optional(),
  name: z.string().optional(),
  email: z.string().email('Invalid email format').optional(),
  phone: z.string().optional(),
  address: z.string().optional(),
  city: z.string().optional(),
  postal_code: z.string().optional(),
  department: z.string().optional(),
  company: z.string().optional(),
}).passthrough(); // Allow additional fields

export const FieldSchemaSchema = z.object({
  name: z.string(),
  display_name: z.string(),
  type: z.enum(['string', 'email', 'phone', 'url', 'address']),
  count: z.number().min(0),
  percentage: z.number().min(0).max(100),
  examples: z.array(z.string()),
});

export const ExtractionPreviewSchema = z.object({
  rows: z.array(ExtractedRowSchema),
  total_rows: z.number().min(0),
  has_more: z.boolean(),
});

export const ExportRequestSchema = z.object({
  fields: z.array(z.string()).min(1, 'At least one field must be selected'),
  format: z.enum(['csv', 'json', 'xlsx']).default('csv'),
  include_headers: z.boolean().default(true),
});

export const ExportResponseSchema = z.object({
  download_url: z.string().url('Invalid download URL format'),
  expires_at: z.date(),
  file_size: z.number().min(0),
  format: z.string(),
});

export const ExtractedDataSchema = z.object({
  rows: z.array(ExtractedRowSchema),
  schema: z.array(FieldSchemaSchema),
  total_rows: z.number().min(0),
  unique_emails: z.number().min(0),
  unique_phones: z.number().min(0),
  unique_addresses: z.number().min(0),
});

