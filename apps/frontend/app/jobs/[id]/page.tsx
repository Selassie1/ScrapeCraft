"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  Clock,
  CheckCircle,
  XCircle,
  AlertCircle,
  Download,
  RefreshCw,
  ArrowLeft,
  Mail,
  Globe,
  Calendar,
  BarChart3,
  ChevronDown,
  ChevronUp,
  Phone,
  User,
} from "lucide-react";
import {
  api,
  JobResponse,
  RowResponse,
  formatJobStatus,
  getJobStatusColor,
} from "@/lib/api";

export default function JobPage() {
  const params = useParams();
  const router = useRouter();
  const jobId = params.id as string;

  const [job, setJob] = useState<JobResponse | null>(null);
  const [rows, setRows] = useState<RowResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [expandedRows, setExpandedRows] = useState<Set<number>>(new Set());

  const fetchJobData = async () => {
    try {
      // Fetch job data first
      const jobData = await api.getJob(jobId);
      setJob(jobData);
      setError(null);

      // Then try to fetch rows (may return empty array if none found)
      try {
        const rowsData = await api.getJobRows(jobId, 100);
        setRows(rowsData);
      } catch (rowsError) {
        // If rows fail to load, just set empty array but don't fail the whole page
        console.warn("Failed to load job rows:", rowsError);
        setRows([]);
      }

      // Stop auto-refresh if job is completed or failed
      if (
        jobData.status === "completed" ||
        jobData.status === "failed" ||
        jobData.status === "cancelled"
      ) {
        setAutoRefresh(false);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch job data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchJobData();
  }, [jobId]);

  useEffect(() => {
    if (!autoRefresh) return;

    const interval = setInterval(fetchJobData, 3000); // Refresh every 3 seconds
    return () => clearInterval(interval);
  }, [autoRefresh]);

  const handleExport = async (format: "csv" | "json") => {
    try {
      const blob = await api.exportJobData(jobId, format);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `scrapecraft-job-${jobId}.${format}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err) {
      alert(
        `Export failed: ${err instanceof Error ? err.message : "Unknown error"}`
      );
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "completed":
        return <CheckCircle className="w-5 h-5 text-green-600" />;
      case "failed":
      case "cancelled":
        return <XCircle className="w-5 h-5 text-red-600" />;
      case "running":
        return <RefreshCw className="w-5 h-5 text-indigo-600 animate-spin" />;
      default:
        return <Clock className="w-5 h-5 text-yellow-600" />;
    }
  };

  const getProgressPercentage = () => {
    if (!job || job.total_pages === 0) return 0;
    return Math.round((job.processed_pages / job.total_pages) * 100);
  };

  const extractEmails = (extractedData: any): string[] => {
    const emails: string[] = [];

    if (extractedData.email) {
      emails.push(extractedData.email);
    }

    if (extractedData.emails && Array.isArray(extractedData.emails)) {
      emails.push(...extractedData.emails);
    }

    return Array.from(new Set(emails)); // Remove duplicates
  };

  const extractPhones = (extractedData: any): string[] => {
    const phones: string[] = [];

    if (extractedData.phone) {
      phones.push(extractedData.phone);
    }

    if (extractedData.phones && Array.isArray(extractedData.phones)) {
      phones.push(...extractedData.phones);
    }

    return Array.from(new Set(phones)); // Remove duplicates
  };

  const toggleRowExpansion = (rowIndex: number) => {
    const newExpanded = new Set(expandedRows);
    if (newExpanded.has(rowIndex)) {
      newExpanded.delete(rowIndex);
    } else {
      newExpanded.add(rowIndex);
    }
    setExpandedRows(newExpanded);
  };

  const ContactDisplayCell = ({
    items,
    type,
    isExpanded,
    onToggle,
  }: {
    items: string[];
    type: "email" | "phone";
    isExpanded: boolean;
    onToggle: () => void;
  }) => {
    const maxVisible = 3;
    const visibleItems = isExpanded ? items : items.slice(0, maxVisible);
    const hasMore = items.length > maxVisible;

    const getItemColor = (type: "email" | "phone") => {
      return type === "email"
        ? "text-green-600 dark:text-green-400"
        : "text-blue-600 dark:text-blue-400";
    };

    if (items.length === 0) {
      return <span className="text-gray-400">None</span>;
    }

    return (
      <div className="space-y-2">
        {visibleItems.map((item, i) => (
          <div
            key={i}
            className={`${getItemColor(type)} font-mono text-xs break-all flex items-center space-x-2 p-2 rounded-lg bg-gray-50/50 dark:bg-gray-700/30 hover:bg-gray-100/70 dark:hover:bg-gray-600/40 transition-colors duration-200`}
          >
            {type === "email" && <Mail className="w-3 h-3 flex-shrink-0" />}
            {type === "phone" && <Phone className="w-3 h-3 flex-shrink-0" />}
            <span className="truncate">{item}</span>
          </div>
        ))}
        {hasMore && (
          <button
            onClick={onToggle}
            className="w-full text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 text-xs flex items-center justify-center space-x-2 py-2 px-3 rounded-lg bg-gray-100/50 dark:bg-gray-700/30 hover:bg-gray-200/70 dark:hover:bg-gray-600/40 transition-all duration-200 group"
          >
            {isExpanded ? (
              <>
                <ChevronUp className="w-3 h-3 group-hover:-translate-y-0.5 transition-transform duration-200" />
                <span>Show less</span>
              </>
            ) : (
              <>
                <ChevronDown className="w-3 h-3 group-hover:translate-y-0.5 transition-transform duration-200" />
                <span>+{items.length - maxVisible} more</span>
              </>
            )}
          </button>
        )}
      </div>
    );
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 dark:from-gray-900 dark:to-gray-800">
        <div className="container mx-auto px-4 py-8">
          <div className="flex items-center justify-center min-h-[400px]">
            <RefreshCw className="w-8 h-8 animate-spin text-blue-600" />
            <span className="ml-2 text-lg text-gray-600 dark:text-gray-300">
              Loading job data...
            </span>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 dark:from-gray-900 dark:to-gray-800">
        <div className="container mx-auto px-4 py-8">
          <div className="flex items-center justify-center min-h-[400px]">
            <div className="text-center">
              <AlertCircle className="w-12 h-12 text-red-600 mx-auto mb-4" />
              <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
                Error Loading Job
              </h2>
              <p className="text-gray-600 dark:text-gray-300 mb-4">{error}</p>
              <button
                onClick={() => router.push("/")}
                className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg"
              >
                Go Home
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (!job) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 dark:from-gray-900 dark:to-gray-800">
        <div className="container mx-auto px-4 py-8">
          <div className="flex items-center justify-center min-h-[400px]">
            <div className="text-center">
              <XCircle className="w-12 h-12 text-red-600 mx-auto mb-4" />
              <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
                Job Not Found
              </h2>
              <p className="text-gray-600 dark:text-gray-300 mb-4">
                The requested job could not be found.
              </p>
              <button
                onClick={() => router.push("/")}
                className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg"
              >
                Go Home
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-100 dark:from-gray-900 dark:via-slate-900 dark:to-indigo-900">
      <div className="container mx-auto px-4 py-8 max-w-7xl">
        {/* Header */}
        <div className="flex items-center mb-8">
          <button
            onClick={() => router.push("/")}
            className="group flex items-center text-gray-600 dark:text-gray-300 hover:text-gray-800 dark:hover:text-gray-100 mr-4 px-4 py-2 rounded-lg hover:bg-white/50 dark:hover:bg-gray-800/50 backdrop-blur-sm transition-all duration-200"
          >
            <ArrowLeft className="w-5 h-5 mr-2 group-hover:-translate-x-1 transition-transform duration-200" />
            <span className="font-medium">Back to Home</span>
          </button>
        </div>

        {/* Job Status Card */}
        <div className="bg-white/80 dark:bg-gray-800/80 backdrop-blur-sm rounded-2xl shadow-xl border border-white/20 dark:border-gray-700/50 p-8 mb-8 hover:shadow-2xl transition-all duration-300">
          <div className="flex items-center justify-between mb-8">
            <h1 className="text-3xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 dark:from-white dark:to-gray-300 bg-clip-text text-transparent">
              Job Status
            </h1>
            <div className="flex items-center space-x-3">
              {getStatusIcon(job.status)}
              <span
                className={`px-4 py-2 rounded-full text-sm font-semibold ${getJobStatusColor(job.status)} shadow-lg`}
              >
                {formatJobStatus(job.status)}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            <div className="group flex items-center space-x-4 p-4 rounded-xl bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-blue-900/20 dark:to-indigo-900/20 hover:from-blue-100 hover:to-indigo-100 dark:hover:from-blue-900/30 dark:hover:to-indigo-900/30 transition-all duration-200">
              <div className="p-2 rounded-lg bg-blue-100 dark:bg-blue-900/50 group-hover:bg-blue-200 dark:group-hover:bg-blue-900/70 transition-colors">
                <Globe className="w-5 h-5 text-blue-600 dark:text-blue-400" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
                  Target URL
                </p>
                <p
                  className="font-semibold text-gray-900 dark:text-white truncate"
                  title={job.url}
                >
                  {job.url}
                </p>
              </div>
            </div>

            <div className="group flex items-center space-x-4 p-4 rounded-xl bg-gradient-to-r from-green-50 to-emerald-50 dark:from-green-900/20 dark:to-emerald-900/20 hover:from-green-100 hover:to-emerald-100 dark:hover:from-green-900/30 dark:hover:to-emerald-900/30 transition-all duration-200">
              <div className="p-2 rounded-lg bg-green-100 dark:bg-green-900/50 group-hover:bg-green-200 dark:group-hover:bg-green-900/70 transition-colors">
                <BarChart3 className="w-5 h-5 text-green-600 dark:text-green-400" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
                  Progress
                </p>
                <p className="font-semibold text-gray-900 dark:text-white">
                  {job.processed_pages} / {job.max_pages} pages
                </p>
              </div>
            </div>

            <div className="group flex items-center space-x-4 p-4 rounded-xl bg-gradient-to-r from-purple-50 to-pink-50 dark:from-purple-900/20 dark:to-pink-900/20 hover:from-purple-100 hover:to-pink-100 dark:hover:from-purple-900/30 dark:hover:to-pink-900/30 transition-all duration-200">
              <div className="p-2 rounded-lg bg-purple-100 dark:bg-purple-900/50 group-hover:bg-purple-200 dark:group-hover:bg-purple-900/70 transition-colors">
                <Mail className="w-5 h-5 text-purple-600 dark:text-purple-400" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
                  Emails Found
                </p>
                <p className="font-semibold text-gray-900 dark:text-white">
                  {job.total_emails}
                </p>
              </div>
            </div>

            <div className="group flex items-center space-x-4 p-4 rounded-xl bg-gradient-to-r from-orange-50 to-amber-50 dark:from-orange-900/20 dark:to-amber-900/20 hover:from-orange-100 hover:to-amber-100 dark:hover:from-orange-900/30 dark:hover:to-amber-900/30 transition-all duration-200">
              <div className="p-2 rounded-lg bg-orange-100 dark:bg-orange-900/50 group-hover:bg-orange-200 dark:group-hover:bg-orange-900/70 transition-colors">
                <Calendar className="w-5 h-5 text-orange-600 dark:text-orange-400" />
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
                  Created
                </p>
                <p className="font-semibold text-gray-900 dark:text-white">
                  {new Date(job.created_at).toLocaleDateString()}
                </p>
              </div>
            </div>
          </div>

          {/* Progress bar */}
          {(job.status === "running" ||
            job.status === "pending" ||
            job.status === "queued") && (
            <div className="mb-8">
              <div className="flex justify-between items-center text-sm text-gray-600 dark:text-gray-400 mb-3">
                <span className="font-medium">Crawling Progress</span>
                <span className="font-semibold text-blue-600 dark:text-blue-400">
                  {getProgressPercentage()}%
                </span>
              </div>
              <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-3 overflow-hidden">
                <div
                  className="bg-gradient-to-r from-blue-500 to-indigo-600 h-3 rounded-full transition-all duration-500 ease-out relative"
                  style={{ width: `${getProgressPercentage()}%` }}
                >
                  <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/30 to-transparent animate-pulse"></div>
                </div>
              </div>
              <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 mt-2">
                <span>{job.processed_pages || 0} pages processed</span>
                <span>{job.total_pages || 0} total pages</span>
              </div>
            </div>
          )}

          {/* Error message */}
          {job.error_message && (
            <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4 mb-6">
              <div className="flex items-center">
                <XCircle className="w-5 h-5 text-red-600 mr-2" />
                <p className="text-red-800 dark:text-red-200">
                  <strong>Error:</strong> {job.error_message}
                </p>
              </div>
            </div>
          )}

          {/* Actions */}
          {job.status === "completed" && rows.length > 0 && (
            <div className="flex space-x-4">
              <button
                onClick={() => handleExport("csv")}
                className="group flex items-center space-x-3 bg-gradient-to-r from-green-600 to-emerald-600 hover:from-green-700 hover:to-emerald-700 text-white px-6 py-3 rounded-xl shadow-lg hover:shadow-xl transform hover:-translate-y-0.5 transition-all duration-200"
              >
                <Download className="w-5 h-5 group-hover:animate-bounce" />
                <span className="font-semibold">Export CSV</span>
              </button>
              <button
                onClick={() => handleExport("json")}
                className="group flex items-center space-x-3 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white px-6 py-3 rounded-xl shadow-lg hover:shadow-xl transform hover:-translate-y-0.5 transition-all duration-200"
              >
                <Download className="w-5 h-5 group-hover:animate-bounce" />
                <span className="font-semibold">Export JSON</span>
              </button>
            </div>
          )}
        </div>

        {/* Results Table */}
        {rows.length > 0 && (
          <div className="bg-white/80 dark:bg-gray-800/80 backdrop-blur-sm rounded-2xl shadow-xl border border-white/20 dark:border-gray-700/50 p-8 hover:shadow-2xl transition-all duration-300">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-2xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 dark:from-white dark:to-gray-300 bg-clip-text text-transparent">
                Extracted Data
              </h2>
              <div className="px-4 py-2 bg-gradient-to-r from-blue-100 to-indigo-100 dark:from-blue-900/30 dark:to-indigo-900/30 rounded-full">
                <span className="text-sm font-semibold text-blue-700 dark:text-blue-300">
                  {rows.length} records
                </span>
              </div>
            </div>

            <div className="overflow-x-auto rounded-xl border border-gray-200/50 dark:border-gray-700/50">
              <table className="w-full table-auto">
                <thead className="bg-gradient-to-r from-gray-50 to-gray-100 dark:from-gray-800 dark:to-gray-700">
                  <tr>
                    <th className="text-left py-4 px-6 font-semibold text-gray-700 dark:text-gray-300 uppercase tracking-wide text-sm">
                      Source URL
                    </th>
                    <th className="text-left py-4 px-6 font-semibold text-gray-700 dark:text-gray-300 uppercase tracking-wide text-sm">
                      Emails
                    </th>
                    <th className="text-left py-4 px-6 font-semibold text-gray-700 dark:text-gray-300 uppercase tracking-wide text-sm">
                      Phones
                    </th>
                    <th className="text-left py-4 px-6 font-semibold text-gray-700 dark:text-gray-300 uppercase tracking-wide text-sm">
                      Page Title
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row, index) => {
                    const emails = extractEmails(row.extracted_data);
                    const phones = extractPhones(row.extracted_data);
                    const title = row.extracted_data.title || "No title";
                    const isExpanded = expandedRows.has(index);

                    return (
                      <tr
                        key={row.id}
                        className={`group hover:bg-gradient-to-r hover:from-blue-50/50 hover:to-indigo-50/50 dark:hover:from-blue-900/10 dark:hover:to-indigo-900/10 transition-all duration-200 ${
                          index % 2 === 0
                            ? "bg-white/50 dark:bg-gray-800/30"
                            : "bg-gray-50/30 dark:bg-gray-700/20"
                        }`}
                      >
                        <td className="py-4 px-6 text-sm">
                          <a
                            href={row.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-blue-600 hover:text-blue-800 dark:text-blue-400 hover:underline truncate max-w-xs block font-medium transition-colors duration-200"
                            title={row.source_url}
                          >
                            {row.source_url}
                          </a>
                        </td>
                        <td className="py-4 px-6 text-sm">
                          <ContactDisplayCell
                            items={emails}
                            type="email"
                            isExpanded={isExpanded}
                            onToggle={() => toggleRowExpansion(index)}
                          />
                        </td>
                        <td className="py-4 px-6 text-sm">
                          <ContactDisplayCell
                            items={phones}
                            type="phone"
                            isExpanded={isExpanded}
                            onToggle={() => toggleRowExpansion(index)}
                          />
                        </td>
                        <td
                          className="py-4 px-6 text-sm text-gray-600 dark:text-gray-300 truncate max-w-xs font-medium"
                          title={title}
                        >
                          {title}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* No results */}
        {job.status === "completed" && rows.length === 0 && (
          <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg p-6">
            <div className="text-center py-8">
              <Mail className="w-12 h-12 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
                No Data Found
              </h3>
              <p className="text-gray-600 dark:text-gray-300">
                No emails or contact information were found on the crawled
                pages.
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
