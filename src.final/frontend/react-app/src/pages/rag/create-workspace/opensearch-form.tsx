import { OpenSearchWorkspaceCreateInput } from "../../../common/types";
import {
  Container,
  Header,
  SpaceBetween,
  FormField,
  Input,
  ExpandableSection,
  Toggle, Tiles,
} from "@cloudscape-design/components";
import EmbeddingSelector from "./embeddings-selector-field";
import { CrossEncoderSelectorField } from "./cross-encoder-selector-field";
import { ChunkSelectorField } from "./chunks-selector";
import { HybridSearchField } from "./hybrid-search-field";
import { LanguageSelectorField } from "./language-selector-field";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { AdvancedRagField } from "./advanced-rag-field.tsx";
import { ChunkingStrategy } from "../../../API.ts";

export const DEFAULT_CHUNK_SIZE = 1000;
export const DEFAULT_CHUNK_OVERLAP = 200;
export const DEFAULT_BREAKPOINT_THRESHOLD_AMOUNT = 92;

export interface OpenSearchFormProps {
  data: OpenSearchWorkspaceCreateInput;
  availableChunkingStrategies: ChunkingStrategy[];
  crossEncodingEnabled: boolean;
  onChange: (data: Partial<OpenSearchWorkspaceCreateInput>) => void;
  errors: Record<string, string | string[]>;
  submitting: boolean;
}

export function OpenSearchForm(props: OpenSearchFormProps) {
  const { t } = useTranslation();
  return (
    <Container
      header={
        <Header variant="h2">
          {t("rag.page.create-workspace.form.opensearch.header")}
        </Header>
      }
      footer={
        <OpenSearchFooter
          data={props.data}
          availableChunkingStrategies={props.availableChunkingStrategies}
          crossEncodingEnabled={props.crossEncodingEnabled}
          onChange={props.onChange}
          errors={props.errors}
          submitting={props.submitting}
        />
      }
    >
      <SpaceBetween size="l">
        <FormField
          label={t(
            "rag.page.create-workspace.form.common.workspace-name.label"
          )}
          errorText={props.errors.name}
        >
          <Input
            placeholder={t(
              "rag.page.create-workspace.form.common.workspace-name.placeholder"
            )}
            disabled={props.submitting}
            value={props.data.name}
            onChange={({ detail: { value } }) =>
              props.onChange({ name: value })
            }
          />
        </FormField>
        <EmbeddingSelector
          submitting={props.submitting}
          selectedModel={props.data.embeddingsModel}
          onChange={props.onChange}
          errors={props.errors}
        />
        <LanguageSelectorField
          errors={props.errors}
          onChange={props.onChange}
          submitting={props.submitting}
          selectedLanguages={props.data.languages}
        />
        <FormField
          label={t(
            "rag.page.create-workspace.form.common.additional-settings.custom-loaders.label"
          )}
          description={t(
            "rag.page.create-workspace.form.common.additional-settings.custom-loaders.description"
          )}
        >
          <Toggle
            disabled={props.submitting}
            checked={props.data.useCustomLoaders || false}
            onChange={({ detail: { checked } }) =>
              props.onChange({ useCustomLoaders: checked })
            }
          >
            {t(
              "rag.page.create-workspace.form.common.additional-settings.custom-loaders.toggle"
            )}
          </Toggle>
        </FormField>
      </SpaceBetween>
    </Container>
  );
}

function OpenSearchFooter(props: {
  data: OpenSearchWorkspaceCreateInput;
  availableChunkingStrategies: ChunkingStrategy[];
  crossEncodingEnabled: boolean;
  onChange: (data: Partial<OpenSearchWorkspaceCreateInput>) => void;
  errors: Record<string, string | string[]>;
  submitting: boolean;
}) {
  const { t } = useTranslation();
  const [noEncodingSelected, setNoEncodingSelected] = useState(
    !props.crossEncodingEnabled
  );
  return (
    <ExpandableSection headerText={t("rag.page.create-workspace.form.common.additional-settings.header")} variant="footer">
      <SpaceBetween size="l">
        <AdvancedRagField
          submitting={props.submitting}
          disabled={false}
          errors={props.errors}
          checked={props.data.advancedRag}
          onChange={props.onChange}
        />
        <CrossEncoderSelectorField
          errors={props.errors}
          submitting={props.submitting}
          disabled={!props.crossEncodingEnabled}
          selectedModel={props.data.crossEncoderModel}
          onChange={(data) => {
            setNoEncodingSelected(data.crossEncoderModel?.value === "__none__");
            props.onChange(data);
          }}
        />
        {/*(2025-03-18) KSH: 하이브리드 검색이 크로스인코더에 종속될 필요는 없어서 조건 분리*/}
        <HybridSearchField
          submitting={props.submitting}
          // disabled={!props.crossEncodingEnabled || noEncodingSelected}
          disabled={noEncodingSelected && false}
          // disabled={false}
          errors={props.errors}
          // (2025-04-13) KSH: 하이브리드 검색과 크로스인코더 옵션 분리
          // checked={props.data.hybridSearch && props.crossEncodingEnabled}
          checked={props.data.hybridSearch}
          onChange={props.onChange}
        />

        <FormField
          label={t(
            "rag.page.create-workspace.form.common.additional-settings.chunking-strategy.label"
          )}
          description={t(
            "rag.page.create-workspace.form.common.additional-settings.chunking-strategy.description"
          )}
        >
          <Tiles
            items={props.availableChunkingStrategies.map(strategy => ({
              value: strategy.name,
              label: strategy.display_name,
              description: strategy.description,
            }))}
            value={props.data.chunkingStrategy}
            onChange={(e) => {
              const chunkSize = ('chunkSize' in props.data) ? props.data.chunkSize : DEFAULT_CHUNK_SIZE
              const chunkOverlap = ('chunkOverlap' in props.data) ? props.data.chunkOverlap : DEFAULT_CHUNK_OVERLAP
              // TODO 청킹 전략이 가변적이 될 수 있도록 함
              if (e.detail.value === "recursive") {
                console.log(`Recursive chunking strategy selected: Chunk Size=${chunkSize}, Chunk Overlap=${chunkOverlap}`);
                props.onChange({
                  chunkingStrategy: "recursive",
                  chunkSize: chunkSize,
                  chunkOverlap: chunkOverlap
                });
              } else if (e.detail.value === "semantic") {
                const breakpointThresholdAmount = ('breakpointThresholdAmount') in props.data ? props.data.breakpointThresholdAmount : DEFAULT_BREAKPOINT_THRESHOLD_AMOUNT;
                console.log(`Semantic chunking strategy selected: Breakpoint Threshold Amount=${breakpointThresholdAmount}, Chunk Size=${chunkSize}, Chunk Overlap=${chunkOverlap}`);
                props.onChange({
                  chunkingStrategy: "semantic",
                  breakpointThresholdAmount: breakpointThresholdAmount,
                  chunkSize: chunkSize,
                  chunkOverlap: chunkOverlap
                });
              } else {
                console.log(`Selected chunking strategy: ${e.detail.value}`);
                props.onChange({
                  chunkingStrategy: "hierarchical",
                });
              }
            }}
          />
        </FormField>
        {props.data.chunkingStrategy && (
          <ChunkSelectorField
            submitting={props.submitting}
            onChange={props.onChange}
            data={props.data}
            chunkingStrategy={props.availableChunkingStrategies.find(s => s.name === props.data.chunkingStrategy)!}
            errors={props.errors}
          />
        )}
      </SpaceBetween>
    </ExpandableSection>
  );
}
