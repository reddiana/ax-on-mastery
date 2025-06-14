import { useTranslation } from "react-i18next";
import { ColumnLayout, FormField, Input } from "@cloudscape-design/components";

interface SemanticChunkingOptionsProps {
  errors: Record<string, string | string[]>;
  data: { breakpointThresholdAmount: number, chunkSize: number, chunkOverlap: number };
  submitting: boolean;
  onChange: (data: Partial<{ breakpointThresholdAmount: number, chunkSize: number, chunkOverlap: number }>) => void;
}

export function SemanticChunkingOptionsField(props: SemanticChunkingOptionsProps) {
  const { t } = useTranslation();
  return (
    <FormField
      label={t("rag.page.create-workspace.form.common.additional-settings.text-splitter.semantic-chunking.label")}
      stretch={true}
      description={t("rag.page.create-workspace.form.common.additional-settings.text-splitter.semantic-chunking.description")}
    >
      <div style={{ width: 'fit-content', marginBottom: '1rem' }}>
        <img
          src="/images/chunks-based-on-embedding-breakpoints.png"
          alt="Chunks based on embedding breakpoints"
          style={{ maxWidth: '100%' }}
        />
        <div style={{
          fontSize: '0.8rem',
          color: '#666',
          marginTop: '8px',
          textAlign: 'left'
        }}>
          Image Source: <a href="https://python.langchain.com/docs/how_to/semantic-chunker/" target="_blank" rel="noopener noreferrer">
          https://python.langchain.com/docs/how_to/semantic-chunker/
        </a>
        </div>
      </div>
      <FormField
        label={t("rag.page.create-workspace.form.common.additional-settings.chunking-strategy.semantic.breakpoint-threshold-amount.label")}
        description={t("rag.page.create-workspace.form.common.additional-settings.chunking-strategy.semantic.breakpoint-threshold-amount.description")}
        errorText={props.errors.breakpointThresholdAmount}
      >
        <Input
          type="number"
          disabled={props.submitting}
          value={props.data.breakpointThresholdAmount.toString()}
          onChange={({ detail: { value } }) =>
            props.onChange({ breakpointThresholdAmount: parseFloat(value) })
          }
        />
      </FormField>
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
