export type Role = "user" | "agent" | "system";
export type VersionSource = "initial" | "agent_edit" | "manual_revert";

export interface ChatMessage {
  id: number;
  search_configuration_id: number;
  role: Role;
  content: string;
  metadata: { applied_criteria_patch?: boolean; criteria_version_after?: number } | null;
  user_id: number | null;
  created_at: string;
}

export interface CriteriaVersion {
  id: number;
  criteria_id: number;
  version: number;
  content: Record<string, unknown>;
  diff: Record<string, unknown> | null;
  editor_user_id: number | null;
  source: VersionSource;
  caused_by_message_id: number | null;
  ts: string;
}

export interface Criteria {
  id: number;
  search_configuration_id: number;
  content: Record<string, unknown>;
  version: number;
  updated_at: string;
  updated_by_user_id: number | null;
}

export interface SearchConfig {
  id: number;
  org_id: number;
  created_by_user_id: number;
  created_at: string;
}

export interface ChatTurn {
  user_message: ChatMessage;
  agent_message: ChatMessage;
  criteria_version_after: CriteriaVersion | null;
}

export interface ChatPage {
  messages: ChatMessage[];
  next_cursor: number | null;
}
