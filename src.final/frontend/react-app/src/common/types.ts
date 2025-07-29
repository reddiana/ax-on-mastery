import { SelectProps } from "@cloudscape-design/components";
// 사용 가능한 provider 타입을 직접 정의
export type SocialProvider = 'Google' | 'Facebook' | 'Amazon' | 'Apple';

export interface AppConfig {
  aws_project_region: string;
  aws_user_pools_id: string;
  aws_user_pools_web_client_id: string;
  config: {
    auth_federated_provider?:
      | { auto_redirect: boolean; custom: true; name: string }
      | {
          auto_redirect: boolean;
          custom: false;
          name: SocialProvider;
        };
    oauth?: {
      domain: string;
      redirectSignIn: string;
      redirectSignOut: string;
      Scopes: [];
      responseType: string;
    };
    rag_enabled: boolean;
    cross_encoders_enabled: boolean;
    sagemaker_embeddings_enabled: boolean;
    api_endpoint: string;
    websocket_endpoint: string;
    default_embeddings_model: string;
    default_cross_encoder_model: string;
    privateWebsite: boolean;
  };
}

export interface NavigationPanelState {
  collapsed?: boolean;
  collapsedSections?: Record<number, boolean>;
}

export type LoadingStatus = "pending" | "loading" | "finished" | "error";
export type ModelProvider = "sagemaker" | "bedrock" | "openai";
export type RagDocumentType =
  | "file"
  | "text"
  | "qna"
  | "website"
  | "rssfeed"
  | "rsspost";
export type Modality = "TEXT" | "IMAGE" | "VIDEO";
export type ModelInterface = "langchain" | "multimodal";

export interface DocumentSubscriptionToggleResult {
  id: string;
  workspaceId: string;
  status: string;
}

export enum DocumentSubscriptionStatus {
  ENABLED = "enabled",
  DISABLED = "disabled",
  UNKNOWN = "unknown",
  DEFAULT = UNKNOWN,
}

export enum UserRole {
  ADMIN = "admin",
  WORKSPACE_MANAGER = "workspace_manager",
}

export interface AuroraWorkspaceCreateInput {
  name: string;
  embeddingsModel: SelectProps.Option | null;
  crossEncoderModel: SelectProps.Option | null;
  languages: readonly SelectProps.Option[];
  metric: string;
  index: boolean;
  hybridSearch: boolean;
  chunkSize: number;
  chunkOverlap: number;
  useCustomLoaders: boolean;
}

// export interface OpenSearchWorkspaceCreateInput {
//   name: string;
//   embeddingsModel: SelectProps.Option | null;
//   languages: readonly SelectProps.Option[];
//   crossEncoderModel: SelectProps.Option | null;
//   advancedRag: boolean;
//   hybridSearch: boolean;
//   chunkSize: number;
//   chunkOverlap: number;
//   useCustomLoaders: boolean;
// }

export interface BaseWorkspaceInput {
  name: string;
  embeddingsModel: SelectProps.Option | null;
  languages: readonly SelectProps.Option[];
  crossEncoderModel: SelectProps.Option | null;
  advancedRag: boolean;
  hybridSearch: boolean;
  useCustomLoaders: boolean;
}

export interface RecursiveChunkingStrategy {
  chunkingStrategy: 'recursive';
  chunkSize: number;
  chunkOverlap: number;
}

export interface SemanticChunkingStrategy {
  chunkingStrategy: 'semantic';
  breakpointThresholdAmount: number;
  chunkSize: number;
  chunkOverlap: number;
}

export interface HierarchicalChunkingStrategy {
  chunkingStrategy: 'hierarchical';
  chunkSize: number;
  chunkOverlap: number;
}

// TODO 청킹 전략이 가변적이 될 수 있도록 함
export type OpenSearchWorkspaceCreateInput = BaseWorkspaceInput &
  (RecursiveChunkingStrategy | SemanticChunkingStrategy | HierarchicalChunkingStrategy);

export interface KendraWorkspaceCreateInput {
  name: string;
  kendraIndex: SelectProps.Option | null;
  useAllData: boolean;
}

export interface BedrockKBWorkspaceCreateInput {
  name: string;
  knowledgeBaseId: SelectProps.Option | null;
  hybridSearch: boolean;
}

export interface ApplicationManageInput {
  id?: string;
  name: string;
  systemPrompt: string;
  systemPromptRag: string;
  condenseSystemPrompt: string;
  selectedRoles: readonly SelectProps.Option[];
  selectedModel: SelectProps.Option | null;
  selectedWorkspace: SelectProps.Option | null;
  allowImageInput: boolean;
  allowDocumentInput: boolean;
  allowVideoInput: boolean;
  enableGuardrails: boolean;
  createTime?: string;
  streaming: boolean;
  maxTokens: number;
  temperature: number;
  topP: number;
  seed: number;
}
