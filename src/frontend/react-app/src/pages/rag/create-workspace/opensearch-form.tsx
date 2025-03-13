import { OpenSearchWorkspaceCreateInput } from "../../../common/types";
import {
  Container,
  Header,
  SpaceBetween,
  FormField,
  Input,
  ExpandableSection,
  Toggle,
} from "@cloudscape-design/components";
import EmbeddingSelector from "./embeddings-selector-field";
import { CrossEncoderSelectorField } from "./cross-encoder-selector-field";
import { ChunkSelectorField } from "./chunks-selector";
import { HybridSearchField } from "./hybrid-search-field";
import { LanguageSelectorField } from "./language-selector-field";
import { useState } from "react";
import { useTranslation } from "react-i18next";

export interface OpenSearchFormProps {
  data: OpenSearchWorkspaceCreateInput;
  crossEncodingEnabled: boolean;
  onChange: (data: Partial<OpenSearchWorkspaceCreateInput>) => void;
  errors: Record<string, string | string[]>;
  submitting: boolean;
}

export function OpenSearchForm(props: OpenSearchFormProps) {
  const { t } = useTranslation();
  return (
    <Container
      header={<Header variant="h2">{t("rag.page.create-workspace.form.opensearch.header")}</Header>}
      footer={
        <OpenSearchFooter
          data={props.data}
          crossEncodingEnabled={props.crossEncodingEnabled}
          onChange={props.onChange}
          errors={props.errors}
          submitting={props.submitting}
        />
      }
    >
      <SpaceBetween size="l">
        <FormField label={t("rag.page.create-workspace.form.common.workspace-name.label")} errorText={props.errors.name}>
          <Input
            placeholder={t("rag.page.create-workspace.form.common.workspace-name.placeholder")}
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
          label={t("rag.page.create-workspace.form.common.additional-settings.custom-loaders.label")}
          description={t("rag.page.create-workspace.form.common.additional-settings.custom-loaders.description")}
        >
          <Toggle
            disabled={props.submitting}
            checked={props.data.useCustomLoaders || false}
            onChange={({ detail: { checked } }) =>
              props.onChange({ useCustomLoaders: checked })
            }
          >
            {t("rag.page.create-workspace.form.common.additional-settings.custom-loaders.toggle")}
          </Toggle>
        </FormField>
      </SpaceBetween>
    </Container>
  );
}

function OpenSearchFooter(props: {
  data: OpenSearchWorkspaceCreateInput;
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
        <HybridSearchField
          submitting={props.submitting}
          disabled={!props.crossEncodingEnabled || noEncodingSelected}
          errors={props.errors}
          checked={props.data.hybridSearch && props.crossEncodingEnabled}
          onChange={props.onChange}
        />
        <ChunkSelectorField
          submitting={props.submitting}
          onChange={props.onChange}
          data={props.data}
          errors={props.errors}
        />
      </SpaceBetween>
    </ExpandableSection>
  );
}
