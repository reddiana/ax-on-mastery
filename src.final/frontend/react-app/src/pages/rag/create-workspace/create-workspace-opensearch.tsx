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
import {
  DEFAULT_BREAKPOINT_THRESHOLD_AMOUNT,
  DEFAULT_CHUNK_OVERLAP,
  DEFAULT_CHUNK_SIZE,
  OpenSearchForm,
} from "./opensearch-form";
import { useTranslation } from "react-i18next";
import { BaseWorkspaceInput, OpenSearchWorkspaceCreateInput } from "../../../common/types.ts";
import { ChunkingStrategy } from "../../../API.ts";

// (2025-03-01) KSH: Expand to support Korean characters.
// const nameRegex = /^[\w+_-]+$/;
// const nameRegex = /^[가-힣a-zA-Z0-9]+$/;
// 유니코드 문자 전체 허용
const nameRegex = /^[\p{L}\p{N}+_-]+$/u;

export default function CreateWorkspaceOpenSearch() {
  const { t } = useTranslation();
  const { openSearchWorkspaceDefaultInput } = useTranslatedConstants();
  const appContext = useContext(AppContext);
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);
  const [globalError, setGlobalError] = useState<string | undefined>(undefined);
  const [availableChunkingStrategies, setAvailableChunkingStrategies] = useState<ChunkingStrategy[]>([]);
  const [isChunkingStrategiesLoaded, setIsChunkingStrategiesLoaded] = useState(false);

  useEffect(() => {
    if (!appContext) return;
    
    const fetchChunkingStrategies = async () => {
      const apiClient = new ApiClient(appContext);
      try {
        const result = await apiClient.chunks.listChunkingStrategies();
        if (result.data?.listChunkingStrategies) {
          console.log('Fetched chunking strategies: ', result.data.listChunkingStrategies)
          setAvailableChunkingStrategies(result.data.listChunkingStrategies);
        }
      } catch (error) {
        console.error('Failed to fetch chunking strategies: ', error);
      } finally {
        setIsChunkingStrategiesLoaded(true);
      }
    };

    fetchChunkingStrategies();
  }, [appContext]);

  const { data, onChange, errors, validate } = useForm<OpenSearchWorkspaceCreateInput>({
    initialValue: () => {
      const baseValue: BaseWorkspaceInput = {
        name: openSearchWorkspaceDefaultInput.name,
        embeddingsModel: EmbeddingsModelHelper.getSelectOption(
          appContext?.config.default_embeddings_model
        ),
        // languages: openSearchWorkspaceDefaultInput.languages.map((lang) => ({
        //   label: lang.label,
        //   value: lang.value,
        // })),
        languages: openSearchWorkspaceDefaultInput.languages,
        crossEncoderModel: OptionsHelper.getSelectOption(
          appContext?.config.default_cross_encoder_model
        ),
        advancedRag: false,
        hybridSearch: appContext?.config.cross_encoders_enabled || false,
        useCustomLoaders: false,
      };

      // RecursiveChunkingStrategy를 기본값으로 사용
      const initialValue: OpenSearchWorkspaceCreateInput = {
        ...baseValue,
        chunkingStrategy: 'recursive',
        chunkSize: 1000,
        chunkOverlap: 200,
      };

      return initialValue;
    },
    // initialValue: () => {
    //   const retValue = {
    //     ...openSearchWorkspaceDefaultInput,
    //     embeddingsModel: EmbeddingsModelHelper.getSelectOption(
    //       appContext?.config.default_embeddings_model
    //     ),
    //     crossEncodingEnabled:
    //       appContext?.config.cross_encoders_enabled || false,
    //     hybridSearch: appContext?.config.cross_encoders_enabled || false,
    //     crossEncoderModel: OptionsHelper.getSelectOption(
    //       appContext?.config.default_cross_encoder_model
    //     ),
    //   };
    //
    //   return retValue;
    // },
    // validate: (form) => {
    //   const errors: Record<string, string | string[]> = {};
    //   const name = form.name.trim();
    //
    //   if (name.trim().length === 0) {
    //     errors.name = "Workspace name is required";
    //   } else if (name.trim().length > 100) {
    //     errors.name = "Workspace name must be less than 100 characters";
    //   } else if (!nameRegex.test(name)) {
    //     errors.name = t("app.global.messages.invalid-characters-in-workspace-name");
    //   }
    //
    //   if (!form.embeddingsModel) {
    //     errors.embeddingsModel = "Embeddings model is required";
    //   } else {
    //     const { provider } = EmbeddingsModelHelper.parseValue(
    //       form.embeddingsModel.value
    //     );
    //
    //     if (provider === "bedrock" && form.chunkSize > 1000) {
    //       errors.chunkSize =
    //         "Chunk size must not greater than 1000 characters for Bedrock models";
    //     }
    //   }
    //
    //   if (form.languages.length === 0) {
    //     errors.languages = "At least one language is required";
    //   } else if (form.languages.length > 3) {
    //     errors.languages = "You can select up to 3 languages";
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
    //   return errors;
    // },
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
      if (
        form.chunkingStrategy === 'recursive' ||
        form.chunkingStrategy === 'semantic' ||
        form.chunkingStrategy === 'hierarchical'
      ) {
        if (form.embeddingsModel) {
          const { provider } = EmbeddingsModelHelper.parseValue(
            form.embeddingsModel.value
          );

          const maxChunkSizeForBedrock = form.chunkingStrategy === 'semantic' ? 3000 : 1000;
          if (provider === "bedrock" && form.chunkSize > maxChunkSizeForBedrock) {
            errors.chunkSize =
              `Chunk size must not greater than ${maxChunkSizeForBedrock} characters for Bedrock models`;
          }
        }

        if (form.chunkSize < 100) {
          errors.chunkSize = "Chunk size must be at least 100 characters";
        } else if (form.chunkSize > 10000) {
          errors.chunkSize = "Chunk size must be less than 10000 characters";
        }

        if (form.chunkOverlap < 0) {
          errors.chunkOverlap = "Chunk overlap must be zero or greater";
        } else if (form.chunkOverlap >= form.chunkSize) {
          errors.chunkOverlap = "Chunk overlap must be less than chunk size";
        }

        if (form.chunkingStrategy === 'semantic') {
            // semantic chunking strategy 검증
            if (form.breakpointThresholdAmount < 10 || form.breakpointThresholdAmount > 99) {
              errors.breakpointThresholdAmount = "Threshold must be between 10 and 99";
            }
        }
      }
      // else if (form.chunkingStrategy === 'semantic') {
      //   // semantic chunking strategy 검증
      //   if (form.breakpointThresholdAmount < 0 || form.breakpointThresholdAmount > 100) {
      //     errors.breakpointThresholdAmount = "Threshold must be between 0 and 100";
      //   }
      // }
      else {
        // 잘못된 chunking strategy가 설정된 경우
        errors.chunkingStrategy = "Invalid chunking strategy selected. Please select either 'recursive' or 'semantic'.";
      }

      return errors;
    },
  });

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

    const apiClient = new ApiClient(appContext);
    try {
      await apiClient.workspaces.createOpenSearchWorkspace({
        name: data.name.trim(),
        embeddingsModelProvider: embeddingsModel.provider,
        embeddingsModelName: embeddingsModel.name,
        crossEncoderModelProvider: crossEncoderModel?.provider,
        crossEncoderModelName: crossEncoderModel?.name,
        languages: data.languages.map((x) => x.value ?? ""),
        advancedRag: data.advancedRag,
        // (2025-03-18) KSH: 하이브리드 검색과 크로스인코더 옵션 분리
        // hybridSearch: data.hybridSearch && crossEncoderSelected,
        hybridSearch: data.hybridSearch,
        chunkingStrategy: data.chunkingStrategy,
        chunkSize: ('chunkSize' in data) ? data.chunkSize : DEFAULT_CHUNK_SIZE,
        chunkOverlap: ('chunkOverlap' in data) ? data.chunkOverlap : DEFAULT_CHUNK_OVERLAP,
        breakpointThresholdAmount: ('breakpointThresholdAmount' in data) ? data.breakpointThresholdAmount : DEFAULT_BREAKPOINT_THRESHOLD_AMOUNT,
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
        {/*<OpenSearchForm*/}
        {/*  data={data}*/}
        {/*  crossEncodingEnabled={appContext?.config.cross_encoders_enabled || false}*/}
        {/*  onChange={(partial) => {*/}
        {/*    // chunkingStrategy가 있는 경우만 타입 변환하여 처리*/}
        {/*    if ('chunkingStrategy' in partial) {*/}
        {/*      const { chunkingStrategy, ...rest } = partial;*/}
        {/*      onChange({*/}
        {/*        ...rest,*/}
        {/*        chunkingStrategy: chunkingStrategy as OpenSearchWorkspaceCreateInput['chunkingStrategy']*/}
        {/*      });*/}
        {/*    } else {*/}
        {/*      // 기존 처리 유지*/}
        {/*      onChange(partial);*/}
        {/*    }*/}
        {/*  }}*/}
        {/*  errors={errors}*/}
        {/*  submitting={submitting}*/}
        {/*/>*/}
      </Form>
    </form>
  );
}
