import {
  ColumnLayout,
  SpaceBetween,
  Box,
  StatusIndicator,
  Container,
  Header,
} from "@cloudscape-design/components";
import { useTranslatedConstants } from "../../../common/constants";
import { ChunkingStrategy, Workspace } from "../../../API";
import { useTranslation } from "react-i18next";
import { useContext, useEffect, useState } from "react";
import { ApiClient } from "../../../common/api-client/api-client.ts";
import { AppContext } from "../../../common/app-context.ts";

// const snakeToCamel = (str: string): string => str.replace(/_([a-z])/g, (_, letter) => letter.toUpperCase());
const camelToSnake = (str: string): string => str.replace(/[A-Z]/g, letter => `_${letter.toLowerCase()}`);
// const snakeToLabel = (str: string): string => str.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
// const labelToSnake = (str: string): string => str.toLowerCase().replace(/\s+/g, '_');

export interface OpenSearchWorkspaceSettingsProps {
  workspace: Workspace;
}

export default function OpenSearchWorkspaceSettings(
  props: OpenSearchWorkspaceSettingsProps
) {
  const { t } = useTranslation();
  const { Labels } = useTranslatedConstants();
  const appContext = useContext(AppContext);
  const [chunkingStrategySpec, setChunkingStrategySpec] = useState<ChunkingStrategy>();
  const [chunkingStrategyParams, setChunkingStrategyParams] = useState<Record<string, string>>();

  // ---------------------------------------------------------------------------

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
          return result.data.listChunkingStrategies;
        }
      } catch (error) {
        console.error("Failed to fetch chunking strategies: ", error);
      }
    };

    fetchChunkingStrategies().then((allStrategies) => {
      if (allStrategies) {
        for (const strategy of allStrategies) {
          // `props.workspace`에 저장되어 있는 청킹 전략 이름을 통해 청킹 전략 스펙을 세팅합니다.
          if (props.workspace.chunkingStrategy === strategy.name) {
            setChunkingStrategySpec(strategy);

            const r: Record<string, string> = {};
            for (const specParam of strategy.parameters) {
              if (props.workspace.chunkingStrategyParameters) {
                for (const actualParam of props.workspace.chunkingStrategyParameters) {
                  // specParam - snake_case
                  // actualParam - camelCase
                  if (actualParam && specParam.name === camelToSnake(actualParam.key)) {
                    r[specParam.name] = actualParam.value;
                  }
                }
              }
            }
            setChunkingStrategyParams(r);
          }
        }
      }
    });
  }, [
    appContext,
    props.workspace.chunkingStrategy,
    props.workspace.chunkingStrategyParameters
  ]);

  // ---------------------------------------------------------------------------

  return (
    <Container
      header={<Header variant="h2">{t("rag.page.workspace-settings.opensearch.header")}</Header>}
    >
      <ColumnLayout columns={4} variant="text-grid">
        <SpaceBetween size="l">
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.workspace-id.label")}</Box>
            <div>{props.workspace.id}</div>
          </div>
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.engine.label")}</Box>
            <div>{Labels.engineMap[props.workspace.engine]}</div>
          </div>
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.name.label")}</Box>
            <div>{props.workspace.name}</div>
          </div>
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.languages.label")}</Box>
            <div>
              {(props.workspace.languages ?? [])
                .map((c) => Labels.languageMap.get(c!))
                .join(", ")}
            </div>
          </div>
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.status.label")}</Box>
            <div>
              <StatusIndicator
                type={Labels.statusTypeMap[props.workspace.status!]}
              >
                {Labels.statusMap[props.workspace.status!]}
              </StatusIndicator>
            </div>
          </div>
        </SpaceBetween>
        <SpaceBetween size="l">
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.embeddings-provider.label")}</Box>
            <div>{props.workspace.embeddingsModelProvider}</div>
          </div>
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.embeddings-model.label")}</Box>
            <div>{props.workspace.embeddingsModelName}</div>
          </div>
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.embeddings-dimension.label")}</Box>
            <div>{props.workspace.embeddingsModelDimensions}</div>
          </div>
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.advanced-rag.label")}</Box>
            <div>{props.workspace.advancedRag ? "Yes" : "No"}</div>
          </div>
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.hybrid-search.label")}</Box>
            <div>{props.workspace.hybridSearch ? "Yes" : "No"}</div>
          </div>
        </SpaceBetween>
        <SpaceBetween size="l">
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.cross-encoder-provider.label")}</Box>
            <div>{props.workspace.crossEncoderModelProvider ?? "None"}</div>
          </div>
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.cross-encoder-model.label")}</Box>
            <div>{props.workspace.crossEncoderModelName ?? "None"}</div>
          </div>
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.metric.label")}</Box>
            <div>
              {
                Labels.distanceFunctionScoreMapOpenSearch[
                  props.workspace.metric ?? ""
                ]
              }
            </div>
          </div>
        </SpaceBetween>
        <SpaceBetween size="l">
          {/*커스텀 로더*/}
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.custom-loaders.label")}</Box>
            <div>{props.workspace.useCustomLoaders ? "Yes" : "No"}</div>
          </div>
          {/*메타데이터 추출*/}
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.load-and-store-settings.extract-metadata.label")}</Box>
            <div>{props.workspace.extractMetadata ? "Yes" : "No"}</div>
          </div>
          {chunkingStrategySpec && chunkingStrategyParams && (
            <>
              <div>
                <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.chunking-strategy.label")}</Box>
                <div>{chunkingStrategySpec.display_name}</div>
              </div>
              {chunkingStrategySpec.parameters.map((parameter) => (
                <div>
                  <Box variant="awsui-key-label">{parameter.display_name}</Box>
                  <div>{chunkingStrategyParams[parameter.name]}</div>
                </div>
              ))}
            </>
          )}
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.statistics.vectors.label")}</Box>
            <div>{props.workspace.vectors}</div>
          </div>
        </SpaceBetween>
      </ColumnLayout>
    </Container>
  );
}
