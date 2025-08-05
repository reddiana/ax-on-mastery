import { SpaceBetween, Button, Form } from "@cloudscape-design/components";
import { useContext, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Utils } from "../../../common/utils";
import { useForm } from "../../../common/hooks/use-form";
import { useTranslatedConstants } from "../../../common/constants.ts";
import { EmbeddingsModelHelper } from "../../../common/helpers/embeddings-model-helper";
import { AppContext } from "../../../common/app-context";
import { OptionsHelper } from "../../../common/helpers/options-helper";
import { ApiClient } from "../../../common/api-client/api-client";
import RouterButton from "../../../components/wrappers/router-button";
import { OpenSearchForm } from "./opensearch-form";
import { useTranslation } from "react-i18next";
import { OpenSearchWorkspaceCreateInput } from "../../../common/types.ts";
import {ChunkingStrategy, ChunkingStrategyParameter} from "../../../API.ts";

// (2025-03-01) KSH: Expand to support Korean characters.
// const nameRegex = /^[\w+_-]+$/;
// const nameRegex = /^[가-힣a-zA-Z0-9]+$/;
// 유니코드 문자 전체 허용
const nameRegex = /^[\p{L}\p{N}+_-]+$/u;

const snakeToCamel = (str: string): string => str.replace(/_([a-z])/g, (_, letter) => letter.toUpperCase());
// const camelToSnake = (str: string): string => str.replace(/[A-Z]/g, letter => `_${letter.toLowerCase()}`);
// const snakeToLabel = (str: string): string => str.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
// const labelToSnake = (str: string): string => str.toLowerCase().replace(/\s+/g, '_');

export default function CreateWorkspaceOpenSearch() {
  const { t } = useTranslation();
  const { openSearchWorkspaceDefaultInput } = useTranslatedConstants();
  const appContext = useContext(AppContext);
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);
  const [globalError, setGlobalError] = useState<string | undefined>(undefined);
  const [availableChunkingStrategies, setAvailableChunkingStrategies] = useState<ChunkingStrategy[]>([]);
  const [isChunkingStrategiesLoaded, setIsChunkingStrategiesLoaded] = useState(false);

  const { data, onChange, errors, validate } = useForm<OpenSearchWorkspaceCreateInput>({
    initialValue: () => {
      const initialValue: OpenSearchWorkspaceCreateInput = {
        name: openSearchWorkspaceDefaultInput.name,
        selectedChunkingStrategy: 'recursive',  // TODO un-hardcode
        allChunkingStrategyParameters: {},  // fetchChunkingStrategies() 함수가 디폴트 값을 가지고 여기를 채움
        embeddingsModel: EmbeddingsModelHelper.getSelectOption(
          appContext?.config.default_embeddings_model
        ),
        languages: openSearchWorkspaceDefaultInput.languages,
        crossEncoderModel: OptionsHelper.getSelectOption(
          appContext?.config.default_cross_encoder_model
        ),
        advancedRag: false,
        hybridSearch: appContext?.config.cross_encoders_enabled || false,
        useCustomLoaders: false,
      };

      return initialValue;
    },
    validate: (form: OpenSearchWorkspaceCreateInput) => {
      const errors: Record<string, string | string[]> = {};
      const name = form.name.trim();

      // 기본 검증
      if (name.length === 0) {
        errors.name = "Workspace name is required";
      } else if (name.length > 100) {
        errors.name = "Workspace name must be less than 100 characters";
      } else if (!nameRegex.test(name)) {
        errors.name = t("app.global.messages.invalid-characters-in-workspace-name");
      }

      if (!form.embeddingsModel) {
        errors.embeddingsModel = "Embeddings model is required";
      }

      if (form.languages.length === 0) {
        errors.languages = "At least one language is required";
      } else if (form.languages.length > 3) {
        errors.languages = "You can select up to 3 languages";
      }

      // Chunking strategy에 따른 검증
      // TODO 정리
      // if (
      //   form.chunkingStrategy === 'recursive' ||
      //   form.chunkingStrategy === 'semantic' ||
      //   form.chunkingStrategy === 'hierarchical'
      // ) {
      //   if (form.embeddingsModel) {
      //     const { provider } = EmbeddingsModelHelper.parseValue(
      //       form.embeddingsModel.value
      //     );
      //
      //     const maxChunkSizeForBedrock = form.chunkingStrategy === 'semantic' ? 3000 : 1000;
      //     if (provider === "bedrock" && form.chunkSize > maxChunkSizeForBedrock) {
      //       errors.chunkSize =
      //         `Chunk size must not greater than ${maxChunkSizeForBedrock} characters for Bedrock models`;
      //     }
      //   }
      //
      //   if (form.chunkSize < 100) {
      //     errors.chunkSize = "Chunk size must be at least 100 characters";
      //   } else if (form.chunkSize > 10000) {
      //     errors.chunkSize = "Chunk size must be less than 10000 characters";
      //   }
      //
      //   if (form.chunkOverlap < 0) {
      //     errors.chunkOverlap = "Chunk overlap must be zero or greater";
      //   } else if (form.chunkOverlap >= form.chunkSize) {
      //     errors.chunkOverlap = "Chunk overlap must be less than chunk size";
      //   }
      //
      //   if (form.chunkingStrategy === 'semantic') {
      //       // semantic chunking strategy 검증
      //       if (form.breakpointThresholdAmount < 10 || form.breakpointThresholdAmount > 99) {
      //         errors.breakpointThresholdAmount = "Threshold must be between 10 and 99";
      //       }
      //   }
      // }
      // else if (form.chunkingStrategy === 'semantic') {
      //   // semantic chunking strategy 검증
      //   if (form.breakpointThresholdAmount < 0 || form.breakpointThresholdAmount > 100) {
      //     errors.breakpointThresholdAmount = "Threshold must be between 0 and 100";
      //   }
      // }
      // else {
      //   // 잘못된 chunking strategy가 설정된 경우
      //   errors.chunkingStrategy = "Invalid chunking strategy selected. Please select either 'recursive' or 'semantic'.";
      // }

      return errors;
    },
  });

  useEffect(() => {
    // 백엔드로부터 청킹 전략 목록을 가져오는 함수 정의
    const fetchChunkingStrategies = async () => {
      if (!appContext) {
        return null;
      }
      const apiClient = new ApiClient(appContext);
      try {
        const result = await apiClient.chunks.listChunkingStrategies();
        if (result.data?.listChunkingStrategies) {
          setAvailableChunkingStrategies(result.data.listChunkingStrategies);
          return result.data.listChunkingStrategies;
        }
      } catch (error) {
        console.error("Failed to fetch chunking strategies: ", error);
      } finally {
        setIsChunkingStrategiesLoaded(true);
      }
    };

    // 위의 `fetchChunkingStrategies()` 함수를 실행한 후, 그 결과를 가지고 `OpenSearchWorkspaceCreateInput` 입력 폼을 업데이트 함
    fetchChunkingStrategies().then((chunkingStrategies) => {
      if (!chunkingStrategies) {
        return;
      }

      const allChunkingStrategyParameters: {
        [strategyName: string]: {
          [paramName: string]: string | number
        }
      } = {};

      for (const strategy of chunkingStrategies) {
        // from list form to map form
        const paramList: ChunkingStrategyParameter[] = strategy.parameters;
        const paramMap: { [paramName: string]: string | number } = {};

        // from list form to map form
        for (const param of paramList) {
          paramMap[snakeToCamel(param.name)] = param.default ?? "";
        }

        allChunkingStrategyParameters[strategy.name] = paramMap;
      }

      console.log("allChunkingStrategyParameters: ", allChunkingStrategyParameters);
      onChange({
        allChunkingStrategyParameters: allChunkingStrategyParameters
      });
    });
  }, [appContext, onChange]);

  const submitForm = async () => {
    if (!validate()) return;
    if (!appContext) return;

    setGlobalError(undefined);
    setSubmitting(true);

    const embeddingsModel = EmbeddingsModelHelper.parseValue(
      data.embeddingsModel?.value
    );

    let crossEncoderModel;
    const crossEncoderSelected =
      data.crossEncoderModel?.value !== "__none__" &&
      appContext?.config.cross_encoders_enabled;
    if (crossEncoderSelected) {
      crossEncoderModel = OptionsHelper.parseValue(
        data.crossEncoderModel?.value
      );
    }

    // from dict from to list form
    const d = data.allChunkingStrategyParameters[data.selectedChunkingStrategy];
    const chunkingStrategyParameters = Object.entries(d).map(([key, value]) => ({ key, value: String(value) }));

    const apiClient = new ApiClient(appContext);
    try {
      await apiClient.workspaces.createOpenSearchWorkspace({
        name: data.name.trim(),
        chunkingStrategy: data.selectedChunkingStrategy,
        // chunkSize: ('chunkSize' in data) ? data.chunkSize as number : 1000,
        // chunkOverlap: ('chunkOverlap' in data) ? data.chunkOverlap as number : 200,
        // breakpointThresholdAmount: ('breakpointThresholdAmount' in data) ? data.breakpointThresholdAmount : 92,
        chunkingStrategyParameters: chunkingStrategyParameters,
        embeddingsModelProvider: embeddingsModel.provider,
        embeddingsModelName: embeddingsModel.name,
        crossEncoderModelProvider: crossEncoderModel?.provider,
        crossEncoderModelName: crossEncoderModel?.name,
        languages: data.languages.map((x) => x.value ?? ""),
        advancedRag: data.advancedRag,
        // (2025-03-18) KSH: 하이브리드 검색과 크로스인코더 옵션 분리
        // hybridSearch: data.hybridSearch && crossEncoderSelected,
        hybridSearch: data.hybridSearch,
        useCustomLoaders: data.useCustomLoaders || false,
      });

      navigate("/rag/workspaces");
      return;
    } catch (e) {
      console.error("Failed to create OpenSearch workspace:", e);
      setSubmitting(false);
      setGlobalError(t("app.global.messages.general-error"));
    }
  };

  if (Utils.isDevelopment()) {
    console.log("re-render");
  }

  return (
    <form onSubmit={(event) => event.preventDefault()}>
      <Form
        actions={
          <SpaceBetween direction="horizontal" size="xs">
            <RouterButton variant="link" href="/rag" disabled={submitting}>
              Cancel
            </RouterButton>
            <Button
              data-testid="create"
              variant="primary"
              onClick={submitForm}
              disabled={submitting}
            >
              {t("rag.page.create-workspace.button.create-workspace")}
            </Button>
          </SpaceBetween>
        }
        errorText={globalError}
      >
        {isChunkingStrategiesLoaded && (
          <OpenSearchForm
            data={data}
            availableChunkingStrategies={availableChunkingStrategies}
            crossEncodingEnabled={
              appContext?.config.cross_encoders_enabled || false
            }
            onChange={onChange}
            errors={errors}
            submitting={submitting}
          />
        )}
      </Form>
    </form>
  );
}
