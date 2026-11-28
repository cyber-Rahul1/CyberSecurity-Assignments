export type Severity = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW' | 'INFO';

export type FindingStatus = 'OPEN' | 'CONFIRMED' | 'IN_PROGRESS' | 'RESOLVED' | 'FALSE_POSITIVE';

export interface Target {
  id: string;
  name: string;
  url: string;
  environment: 'PRODUCTION' | 'STAGING' | 'DEVELOPMENT';
  scopeType: 'WEB_APP' | 'API' | 'MICROSERVICE';
  criticality: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
  createdAt: string;
  lastScannedAt?: string;
  totalVulnerabilities: number;
  // Authenticated scan configuration
  requiresAuth?: boolean;
  authUsername?: string;
  authPassword?: string;
}

export type ScanStatus = 'QUEUED' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'STOPPED';

export interface Scan {
  id: string;
  targetId: string;
  targetName: string;
  targetUrl: string;
  scanType: 'FULL' | 'QUICK' | 'API_FOCUSED' | 'OWASP_TOP_10';
  status: ScanStatus;
  progress: number; // 0 - 100
  startedAt: string;
  completedAt?: string;
  highCount: number;
  mediumCount: number;
  lowCount: number;
  criticalCount: number;
  infoCount: number;
}

export interface Finding {
  id: string;
  scanId: string;
  targetId: string;
  targetName: string;
  title: string;
  severity: Severity;
  status: FindingStatus;
  category: 'INJECTION' | 'AUTH' | 'BROKEN_ACCESS' | 'CONFIG' | 'CRYPTOGRAPHIC' | 'DISCLOSURE' | 'SSRF' | 'XSS';
  cwe: string;
  cvss: number;
  path: string;
  method: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH';
  discoveredAt: string;
  description: string;
  impact: string;
  remediation: string;
  evidence: {
    request: string;
    response: string;
    proofPayload?: string;
  };
}

export interface User {
  id: string;
  name: string;
  email: string;
  role: 'SECURITY_LEAD' | 'ANALYST' | 'VIEWER';
  avatar?: string;
}

export interface SecurityReport {
  id: string;
  title: string;
  targetId: string;
  targetName: string;
  generatedAt: string;
  format: 'PDF' | 'JSON' | 'CSV';
  sizeBytes: number;
  status: 'READY' | 'GENERATING';
}
