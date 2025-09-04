export interface ExtractedRow {
  id: string;
  job_id: string;
  page_url: string;
  contact_url?: string;
  name?: string;
  email?: string;
  phone?: string;
  address?: string;
  city?: string;
  postal_code?: string;
  department?: string;
  company?: string;
  [key: string]: any; // Allow additional fields
}

export interface ExtractedData {
  rows: ExtractedRow[];
  schema: FieldSchema[];
  total_rows: number;
  unique_emails: number;
  unique_phones: number;
  unique_addresses: number;
}

export interface FieldSchema {
  name: string;
  display_name: string;
  type: 'string' | 'email' | 'phone' | 'url' | 'address';
  count: number;
  percentage: number;
  examples: string[];
}

export interface ExtractionPreview {
  rows: ExtractedRow[];
  total_rows: number;
  has_more: boolean;
}

export interface ExportRequest {
  fields: string[];
  format: 'csv' | 'json' | 'xlsx';
  include_headers: boolean;
}

export interface ExportResponse {
  download_url: string;
  expires_at: Date;
  file_size: number;
  format: string;
}

