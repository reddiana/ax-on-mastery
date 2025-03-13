import { ColumnLayout, FormField, Input } from "@cloudscape-design/components";
import { useTranslation } from "react-i18next";

interface ChunkSelectorProps {
  errors: Record<string, string | string[]>;
  data: { chunkSize: number; chunkOverlap: number };
  submitting: boolean;
  onChange: (
    data: Partial<{ chunkSize: number; chunkOverlap: number }>
  ) => void;
}

export function ChunkSelectorField(props: ChunkSelectorProps) {
  const { t } = useTranslation();
  return (
    <FormField
      label={t("rag.page.create-workspace.form.common.additional-settings.text-splitter.label")}
      stretch={true}
      description={t("rag.page.create-workspace.form.common.additional-settings.text-splitter.description")}
    >
      <ColumnLayout columns={2}>
        <FormField label={t("rag.page.create-workspace.form.common.additional-settings.text-splitter.chunk-size.label")} errorText={props.errors.chunkSize}>
          <Input
            type="number"
            disabled={props.submitting}
            value={props.data.chunkSize.toString()}
            onChange={({ detail: { value } }) =>
              props.onChange({ chunkSize: parseInt(value) })
            }
          />
        </FormField>
        <FormField label={t("rag.page.create-workspace.form.common.additional-settings.text-splitter.chunk-overlap.label")} errorText={props.errors.chunkOverlap}>
          <Input
            type="number"
            disabled={props.submitting}
            value={props.data.chunkOverlap.toString()}
            onChange={({ detail: { value } }) =>
              props.onChange({ chunkOverlap: parseInt(value) })
            }
          />
        </FormField>
      </ColumnLayout>
    </FormField>
  );
}
