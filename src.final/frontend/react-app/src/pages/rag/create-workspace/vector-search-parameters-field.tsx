import { useTranslation } from "react-i18next";
import { FormField, Input, SpaceBetween } from "@cloudscape-design/components";
import { OpenSearchWorkspaceCreateInput } from "../../../common/types.ts";

interface VectorSearchParametersProps {
  data: Record<string, string | number>;
  onChange: (data: Partial<OpenSearchWorkspaceCreateInput>) => void;
  submitting: boolean;
  errors: Record<string, string | string[]>;
}

export function VectorSearchParametersField(props: VectorSearchParametersProps) {
  const { t } = useTranslation();

  return (
    <SpaceBetween size="m">
      <FormField
        label={t("rag.page.create-workspace.form.common.vector-search-parameters.m.label")}
        description={t("rag.page.create-workspace.form.common.vector-search-parameters.m.description")}
        errorText={props.errors.mValue}
      >

        {/* m_value */}

        <Input
          type="number"
          value={props.data["m_value"] as string}
          disabled={props.submitting}
          onChange={({ detail: { value } }) => {
            props.data["m_value"] = value;
            props.onChange({
              vectorSearchParameters: props.data
            });
          }}
        />
      </FormField>

      {/* ef_construction */}

      <FormField
        label={t("rag.page.create-workspace.form.common.vector-search-parameters.ef-construction.label")}
        description={t("rag.page.create-workspace.form.common.vector-search-parameters.ef-construction.description")}
        errorText={props.errors.efConstruction}
      >
        <Input
          type="number"
          value={props.data["ef_construction"] as string}
          disabled={props.submitting}
          onChange={({ detail: { value } }) => {
            props.data["ef_construction"] = value;
            props.onChange({
              vectorSearchParameters: props.data
            });
          }}
        />
      </FormField>

      {/* ef_search */}

      <FormField
        label={t("rag.page.create-workspace.form.common.vector-search-parameters.ef-search.label")}
        description={t("rag.page.create-workspace.form.common.vector-search-parameters.ef-search.description")}
        errorText={props.errors.efSearch}
      >
        <Input
          type="number"
          value={props.data["ef_search"] as string}
          disabled={props.submitting}
          onChange={({ detail: { value } }) => {
            props.data["ef_search"] = value;
            props.onChange({
              vectorSearchParameters: props.data
            });
          }}
        />
      </FormField>
    </SpaceBetween>
  );
}
