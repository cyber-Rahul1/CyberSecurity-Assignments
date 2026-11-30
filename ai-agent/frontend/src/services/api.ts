import {
  HealthResponse,
  ModelStatus,
  ChatResponse,
  ChatMessage,
  KnowledgeResponse,
  LabChallenge,
  AgentRunStatus,
  TrajectorySummary,
} from '../types';

const API_BASE = 'http://127.0.0.1:8000';

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/api/health`);
  if (!res.ok) throw new Error('Health check failed');
  return res.json();
}

export async function fetchModelStatus(): Promise<ModelStatus> {
  const res = await fetch(`${API_BASE}/api/model/status`);
  if (!res.ok) throw new Error('Failed to fetch model status');
  return res.json();
}

export async function loadModel(): Promise<{ success: boolean; message: string; status: ModelStatus }> {
  const res = await fetch(`${API_BASE}/api/model/load`, { method: 'POST' });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to load model');
  }
  return res.json();
}

export async function sendChatMessage(
  messages: ChatMessage[],
  conversationId?: string,
  useRag: boolean = true
): Promise<ChatResponse> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 90000); // 90s safety timeout

  try {
    const res = await fetch(`${API_BASE}/api/agent/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        messages,
        conversation_id: conversationId,
        use_rag: useRag,
        max_tokens: 256,
        temperature: 0.0,
      }),
      signal: controller.signal,
    });
    clearTimeout(timeoutId);

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Chat request failed');
    }
    return res.json();
  } catch (err: any) {
    clearTimeout(timeoutId);
    if (err.name === 'AbortError') {
      throw new Error('Inference request timed out after 90 seconds.');
    }
    throw err;
  }
}

export async function queryKnowledge(query: string, minScore = 3.0, topK = 2): Promise<KnowledgeResponse> {
  const res = await fetch(`${API_BASE}/api/knowledge/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, min_score: minScore, top_k: topK }),
  });
  if (!res.ok) throw new Error('Knowledge query failed');
  return res.json();
}

export async function fetchChallenges(): Promise<LabChallenge[]> {
  const res = await fetch(`${API_BASE}/api/lab/challenges`);
  if (!res.ok) throw new Error('Failed to fetch challenges');
  return res.json();
}

export async function triggerAgentRun(challengeKey: string): Promise<AgentRunStatus> {
  const res = await fetch(`${API_BASE}/api/agent/runs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ challenge_key: challengeKey }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to trigger run');
  }
  return res.json();
}

export async function fetchAgentRuns(): Promise<AgentRunStatus[]> {
  const res = await fetch(`${API_BASE}/api/agent/runs`);
  if (!res.ok) throw new Error('Failed to fetch runs');
  return res.json();
}

export async function fetchAgentRunById(runId: string): Promise<AgentRunStatus> {
  const res = await fetch(`${API_BASE}/api/agent/runs/${runId}`);
  if (!res.ok) throw new Error('Failed to fetch run details');
  return res.json();
}

export async function fetchTrajectories(): Promise<TrajectorySummary[]> {
  const res = await fetch(`${API_BASE}/api/trajectories`);
  if (!res.ok) throw new Error('Failed to fetch trajectories');
  return res.json();
}

export async function fetchTrajectoryDetail(runId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/api/trajectories/${runId}`);
  if (!res.ok) throw new Error('Failed to fetch trajectory detail');
  return res.json();
}
