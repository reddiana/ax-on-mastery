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

export interface OpenSearchWorkspaceSettingsProps {
  workspace: Workspace;
}

export default function OpenSearchWorkspaceSettings(
  props: OpenSearchWorkspaceSettingsProps
) {
  const { t } = useTranslation();
  const { Labels } = useTranslatedConstants();
  const appContext = useContext(AppContext);
  const [selectedChunkingStrategy, setSelectedChunkingStrategy] = useState<ChunkingStrategy>();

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
      console.log("fetchChunkingStrategies result: ", allStrategies);
      if (allStrategies) {
        for (const strategy of allStrategies) {
          if (strategy.name === props.workspace.chunkingStrategy) {
            setSelectedChunkingStrategy(strategy);
          }
        }
      }
    });
  }, [appContext, props.workspace.chunkingStrategy]);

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
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.custom-loaders.label")}</Box>
            <div>{props.workspace.useCustomLoaders ? "Yes" : "No"}</div>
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
          {selectedChunkingStrategy && (
            <>
              <div>
                <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.chunking-strategy.label")}</Box>
                <div>{selectedChunkingStrategy.display_name}</div>
              </div>
              {selectedChunkingStrategy.parameters.map((parameter) => (
                <>
                  <Box variant="awsui-key-label">{parameter.display_name}</Box>
                  {/* TODO 정리 -> 장기적으로 워크스페이스별 청킹 전략 관련 변수들을 Self-contained JSON 구조체로 변경할 것인지 고려 필요 -> 현재는 유지 */}
                  <div>{
                    parameter.name === "chunk_size" || parameter.name === "chunkSize" ? props.workspace.chunkSize :
                    parameter.name === "chunk_overlap" || parameter.name === "chunkOverlap" ? props.workspace.chunkOverlap :
                    parameter.name === "breakpoint_threshold_amount" || parameter.name === "breakpointThresholdAmount" ? props.workspace.breakpointThresholdAmount :
                    parameter.name === "parent_chunk_size" || parameter.name === "parentChunkSize" ? props.workspace.parentChunkSize :
                    parameter.name === "parent_chunk_overlap" || parameter.name === "parentChunkOverlap" ? props.workspace.parentChunkOverlap :
                    parameter.name === "child_chunk_size" || parameter.name === "childChunkSize" ? props.workspace.childChunkSize :
                    parameter.name === "child_chunk_overlap" || parameter.name === "childChunkOverlap" ? props.workspace.childChunkOverlap :
                    "N/A"
                  }</div>
                </>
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
