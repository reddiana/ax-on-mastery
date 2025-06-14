import {
  ColumnLayout,
  SpaceBetween,
  Box,
  StatusIndicator,
  Container,
  Header,
} from "@cloudscape-design/components";
import { useTranslatedConstants } from "../../../common/constants";
import { Workspace } from "../../../API";
import { useTranslation } from "react-i18next";
import { CHUNKING_STRATEGIES } from "../constants/rag-constants.tsx";
import { DEFAULT_BREAKPOINT_THRESHOLD_AMOUNT } from "../create-workspace/opensearch-form.tsx";

export interface OpenSearchWorkspaceSettingsProps {
  workspace: Workspace;
}

export default function OpenSearchWorkspaceSettings(
  props: OpenSearchWorkspaceSettingsProps
) {
  const { t } = useTranslation();
  const { Labels } = useTranslatedConstants();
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
          <div>
            <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.chunking-strategy.label")}</Box>
            <div>{CHUNKING_STRATEGIES()[props.workspace.chunkingStrategy ?? "recursive"].text}</div>
          </div>
          {/* If "chunkingStrategy = "recursive", then show up chunkSize and chunkOverlap. */}
          {props.workspace.chunkingStrategy === "recursive" && (
            <>
              <div>
                <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.chunk-size.label")}</Box>
                <div>{props.workspace.chunkSize}</div>
              </div>
              <div>
                <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.chunk-overlap.label")}</Box>
                <div>{props.workspace.chunkOverlap}</div>
              </div>
            </>
          )}
          {/* If "chunkingStrategy = "semantic", then show up breakpointThresholdAmount. */}
          {props.workspace.chunkingStrategy === "semantic" && (
            <>
              <div>
                <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.chunking-strategy.semantic.breakpoint-threshold-amount.label")}</Box>
                {/* If the value is null or 0, then show up as the default value. */}
                <div>
                  {props.workspace.breakpointThresholdAmount || DEFAULT_BREAKPOINT_THRESHOLD_AMOUNT}
                </div>
              </div>
              <div>
                <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.chunk-size.label")}</Box>
                <div>{props.workspace.chunkSize}</div>
              </div>
              <div>
                <Box variant="awsui-key-label">{t("rag.page.workspace-settings.common.additional-settings.chunk-overlap.label")}</Box>
                <div>{props.workspace.chunkOverlap}</div>
              </div>
            </>
          )}
        </SpaceBetween>
      </ColumnLayout>
    </Container>
  );
}
