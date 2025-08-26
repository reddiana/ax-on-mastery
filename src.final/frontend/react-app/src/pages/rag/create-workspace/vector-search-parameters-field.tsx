import { useTranslation } from "react-i18next";
import { FormField, Input, Select, SelectProps, SpaceBetween } from "@cloudscape-design/components";
import { OpenSearchWorkspaceCreateInput } from "../../../common/types";

interface VectorSearchParametersProps {
  data: Record<string, string | number | SelectProps.Option>;
  onChange: (data: Partial<OpenSearchWorkspaceCreateInput>) => void;
  submitting: boolean;
  errors: Record<string, string | string[]>;
}

export function VectorSearchParametersField(props: VectorSearchParametersProps) {
  const { t } = useTranslation();

  return (
    <SpaceBetween size="m">

      {/* similarity_metric */}

      <FormField
        label={t("rag.page.create-workspace.form.common.vector-search-parameters.similarity-metric.label")}
        description={t("rag.page.create-workspace.form.common.vector-search-parameters.similarity-metric.description")}
        errorText={props.errors.mValue}
      >

        <Select
          options={
            [
              { label: "L2", value: "l2" },
              { label: "Cosine Similarity", value: "cosinesimil" },
              { label: "Inner Product", value: "innerproduct" },
              { label: "L1", value: "l1" },
              { label: "L∞", value: "linf" },
            ]
          }
          selectedOption={props.data["similarity_metric"] as SelectProps.Option}
          disabled={props.submitting}
          statusType="finished"
          placeholder={t("rag.page.create-workspace.form.common.vector-search-parameters.similarity-metric.placeholder")}
          selectedAriaLabel="Selected"
          onChange={({ detail: { selectedOption } }) => {
            props.data["similarity_metric"] = selectedOption;
            props.onChange({
              vectorSearchParameters: props.data
            });
          }}
        />
      </FormField>

      {/* m_value */}

      <FormField
        label={t("rag.page.create-workspace.form.common.vector-search-parameters.m.label")}
        description={t("rag.page.create-workspace.form.common.vector-search-parameters.m.description")}
        errorText={props.errors.mValue}
      >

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
