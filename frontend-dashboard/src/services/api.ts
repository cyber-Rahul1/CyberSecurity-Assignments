import { Target, Scan, Finding, SecurityReport } from '../types';
import { INITIAL_TARGETS, INITIAL_SCANS, INITIAL_FINDINGS, INITIAL_REPORTS } from '../data/mockData';

// Simulated realistic network latency helper (300ms - 800ms)
const simulateLatency = async (min = 300, max = 800) => {
  const delay = Math.floor(Math.random() * (max - min + 1)) + min;
  await new Promise(res => setTimeout(res, delay));
};

// Local storage session keys
const STORAGE_KEYS = {
  TARGETS: 'apex_sec_targets',
  SCANS: 'apex_sec_scans',
  FINDINGS: 'apex_sec_findings',
  REPORTS: 'apex_sec_reports',
  FAIL_NEXT_API: 'apex_sec_fail_next_api',
};

// In-memory / session-backed state
const getStored = <T>(key: string, fallback: T): T => {
  try {
    const val = localStorage.getItem(key);
    return val ? JSON.parse(val) : fallback;
  } catch {
    return fallback;
  }
};

const setStored = <T>(key: string, val: T): void => {
  try {
    localStorage.setItem(key, JSON.stringify(val));
  } catch (e) {
    console.error('LocalStorage write failed:', e);
  }
};

// API Client
export const api = {
  // Test failure toggle (to satisfy handled API error requirement)
  setFailNextApi: (fail: boolean) => {
    localStorage.setItem(STORAGE_KEYS.FAIL_NEXT_API, fail ? '1' : '0');
  },
  
  isFailNextApi: (): boolean => {
    return localStorage.getItem(STORAGE_KEYS.FAIL_NEXT_API) === '1';
  },

  checkSimulatedFailure: () => {
    if (localStorage.getItem(STORAGE_KEYS.FAIL_NEXT_API) === '1') {
      localStorage.removeItem(STORAGE_KEYS.FAIL_NEXT_API);
      throw new Error('SIMULATED_GATEWAY_ERROR: The remote scanning agent or database timed out. (503 Service Unavailable)');
    }
  },

  // TARGETS CRUD
  getTargets: async (): Promise<Target[]> => {
    await simulateLatency();
    api.checkSimulatedFailure();
    return getStored<Target[]>(STORAGE_KEYS.TARGETS, INITIAL_TARGETS);
  },

  createTarget: async (targetData: Omit<Target, 'id' | 'createdAt' | 'totalVulnerabilities'>): Promise<Target> => {
    await simulateLatency();
    api.checkSimulatedFailure();
    const targets = getStored<Target[]>(STORAGE_KEYS.TARGETS, INITIAL_TARGETS);
    const newTarget: Target = {
      ...targetData,
      id: `tgt-${Date.now().toString().slice(-4)}`,
      createdAt: new Date().toISOString(),
      totalVulnerabilities: 0
    };
    const updated = [newTarget, ...targets];
    setStored(STORAGE_KEYS.TARGETS, updated);
    return newTarget;
  },

  updateTarget: async (id: string, updates: Partial<Target>): Promise<Target> => {
    await simulateLatency();
    api.checkSimulatedFailure();
    const targets = getStored<Target[]>(STORAGE_KEYS.TARGETS, INITIAL_TARGETS);
    const idx = targets.findIndex(t => t.id === id);
    if (idx === -1) throw new Error('Target not found');
    targets[idx] = { ...targets[idx], ...updates };
    setStored(STORAGE_KEYS.TARGETS, targets);
    return targets[idx];
  },

  deleteTarget: async (id: string): Promise<boolean> => {
    await simulateLatency();
    api.checkSimulatedFailure();
    const targets = getStored<Target[]>(STORAGE_KEYS.TARGETS, INITIAL_TARGETS);
    const filtered = targets.filter(t => t.id !== id);
    setStored(STORAGE_KEYS.TARGETS, filtered);
    return true;
  },

  // SCANS
  getScans: async (): Promise<Scan[]> => {
    await simulateLatency();
    api.checkSimulatedFailure();
    return getStored<Scan[]>(STORAGE_KEYS.SCANS, INITIAL_SCANS);
  },

  triggerScan: async (targetId: string, scanType: Scan['scanType']): Promise<Scan> => {
    await simulateLatency();
    api.checkSimulatedFailure();
    const targets = getStored<Target[]>(STORAGE_KEYS.TARGETS, INITIAL_TARGETS);
    const target = targets.find(t => t.id === targetId);
    if (!target) throw new Error('Target not found');

    const scans = getStored<Scan[]>(STORAGE_KEYS.SCANS, INITIAL_SCANS);
    const newScan: Scan = {
      id: `scn-${Date.now().toString().slice(-4)}`,
      targetId: target.id,
      targetName: target.name,
      targetUrl: target.url,
      scanType,
      status: 'RUNNING',
      progress: 5,
      startedAt: new Date().toISOString(),
      criticalCount: 0,
      highCount: 0,
      mediumCount: 0,
      lowCount: 0,
      infoCount: 0
    };
    const updated = [newScan, ...scans];
    setStored(STORAGE_KEYS.SCANS, updated);
    return newScan;
  },

  // FINDINGS
  getFindings: async (): Promise<Finding[]> => {
    await simulateLatency();
    api.checkSimulatedFailure();
    return getStored<Finding[]>(STORAGE_KEYS.FINDINGS, INITIAL_FINDINGS);
  },

  getFindingById: async (id: string): Promise<Finding> => {
    await simulateLatency();
    api.checkSimulatedFailure();
    const findings = getStored<Finding[]>(STORAGE_KEYS.FINDINGS, INITIAL_FINDINGS);
    const finding = findings.find(f => f.id === id);
    if (!finding) throw new Error(`Finding with ID ${id} not found`);
    return finding;
  },

  updateFindingStatus: async (id: string, status: Finding['status']): Promise<Finding> => {
    await simulateLatency();
    api.checkSimulatedFailure();
    const findings = getStored<Finding[]>(STORAGE_KEYS.FINDINGS, INITIAL_FINDINGS);
    const idx = findings.findIndex(f => f.id === id);
    if (idx === -1) throw new Error('Finding not found');
    findings[idx] = { ...findings[idx], status };
    setStored(STORAGE_KEYS.FINDINGS, findings);
    return findings[idx];
  },

  // REPORTS
  getReports: async (): Promise<SecurityReport[]> => {
    await simulateLatency();
    api.checkSimulatedFailure();
    return getStored<SecurityReport[]>(STORAGE_KEYS.REPORTS, INITIAL_REPORTS);
  },

  generateReport: async (targetId: string, format: SecurityReport['format']): Promise<SecurityReport> => {
    await simulateLatency(600, 1200);
    api.checkSimulatedFailure();
    const targets = getStored<Target[]>(STORAGE_KEYS.TARGETS, INITIAL_TARGETS);
    const target = targets.find(t => t.id === targetId) || targets[0];
    
    const reports = getStored<SecurityReport[]>(STORAGE_KEYS.REPORTS, INITIAL_REPORTS);
    const newReport: SecurityReport = {
      id: `rep-${Date.now().toString().slice(-4)}`,
      title: `${target.name} - Executive Summary [${format}]`,
      targetId: target.id,
      targetName: target.name,
      generatedAt: new Date().toISOString(),
      format,
      sizeBytes: Math.floor(Math.random() * 2000000) + 100000,
      status: 'READY'
    };
    const updated = [newReport, ...reports];
    setStored(STORAGE_KEYS.REPORTS, updated);
    return newReport;
  }
};
