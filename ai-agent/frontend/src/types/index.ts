export interface HealthResponse {
  status: string;
  timestamp: string;
  version: string;
  device: string;
  gpu_available: boolean;
}

export interface ModelStatus {
  base_model: string;
  adapter_path: string;
  adapter_loaded: boolean;
  adapter_verified: boolean;
  adapter_sha256: string;
  device: string;
  precision: string;
  attention: string;
  context_length: number;
  gpu_available: boolean;
  vram_allocated_mb: number;
  vram_reserved_mb: number;
}

export interface RetrievedReference {
  chunk_id: string;
  source: string;
  category: string;
  content: string;
  score: number;
}

export interface ChatMessage {
  role: 'user' | 'assistant' | 'system';
  content: string;
  tool_events?: ToolExecutionRecord[];
  timeline?: ExecutionTimelineStep[];
}

export interface ToolExecutionRecord {
  tool_name: string;
  arguments: Record<string, any>;
  status: string;
  output?: string;
  error?: string;
  duration_ms: number;
  parse_duration_ms?: number;
  validation_duration_ms?: number;
  exec_duration_ms?: number;
  timestamp?: string;
}

export interface ExecutionTimelineStep {
  step_type: string;
  name: string;
  status: string;
  duration_ms: number;
  timestamp: string;
  details?: Record<string, any>;
}

export interface ChatResponse {
  conversation_id: string;
  response: string;
  references: RetrievedReference[];
  tool_calls: any[];
  tool_events?: ToolExecutionRecord[];
  timeline?: ExecutionTimelineStep[];
  rag_triggered: boolean;
  intent: string | null;
  inference_latency_ms: number;
  retrieval_latency_ms: number;
  input_tokens?: number;
  output_tokens?: number;
}

export interface KnowledgeResponse {
  query: string;
  is_security_intent: boolean;
  detected_category: string;
  retrieval_latency_ms: number;
  results: RetrievedReference[];
}

export interface LabChallenge {
  key: string;
  name: string;
  category: string;
  difficulty: number;
  description: string;
}

export interface AgentRunStatus {
  run_id: string;
  challenge_key: string;
  challenge_name: string;
  status: 'queued' | 'running' | 'completed' | 'failed';
  before_solved: boolean;
  after_solved: boolean;
  step_count: number;
  tool_calls: any[];
  webhook_verified: boolean;
  final_response?: string;
  error?: string;
  created_at: string;
  completed_at?: string;
}

export interface TrajectorySummary {
  run_id: string;
  timestamp: string;
  challenge_key: string;
  objective_status: string;
  step_count: number;
  independently_verified: boolean;
  webhook_events: any[];
  file_name: string;
}
