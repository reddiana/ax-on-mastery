import { ColumnLayout, FormField, Input } from "@cloudscape-design/components";
import { useTranslation } from "react-i18next";
import { ChunkingStrategy } from "../../../API";
import { OpenSearchWorkspaceCreateInput } from "../../../common/types";

interface ChunkParameter {
  name: string;
  type: 'int' | 'float' | 'string';
  default: string | number;
  description: string;
}

interface ChunkSelectorProps {
  errors: Record<string, string | string[]>;
  data: OpenSearchWorkspaceCreateInput;
  submitting: boolean;
  chunkingStrategy: ChunkingStrategy;
  onChange: (data: Partial<OpenSearchWorkspaceCreateInput>) => void;
}

export function ChunkSelectorField(props: ChunkSelectorProps) {
  const { t } = useTranslation();
  
  if (!props.chunkingStrategy.parameters) {
    return null;
  }

  let parameters;
  try {
    parameters = JSON.parse(props.chunkingStrategy.parameters);
  } catch (error) {
    console.error("Failed to parse the chunking strategy parameters: ", error);
    return null;
  }

  const renderField = (param: ChunkParameter) => {
    const fieldName = param.name === 'chunk_size' ? 'chunkSize' : 
                     param.name === 'chunk_overlap' ? 'chunkOverlap' :
                     param.name === 'breakpoint_threshold_amount' ? 'breakpointThresholdAmount' :
                     param.name;
    
    const value =
      (props.data as unknown as Record<string, unknown>)[fieldName] ??
      param.default;
    
    return (
      <FormField 
        key={param.name}
        label={param.name.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
        description={param.description}
        errorText={props.errors[fieldName]}
      >
        <Input
          type={param.type === 'int' || param.type === 'float' ? 'number' : 'text'}
          disabled={props.submitting}
          value={value?.toString() || ''}
          onChange={({ detail: { value } }) => {
            const parsedValue = param.type === 'int' ? parseInt(value) :
                              param.type === 'float' ? parseFloat(value) : value;
            props.onChange({ [fieldName]: parsedValue });
          }}
        />
      </FormField>
    );
  };

  return (
    <FormField
      label={t("rag.page.create-workspace.form.common.additional-settings.text-splitter.label")}
      stretch={true}
      description={t("rag.page.create-workspace.form.common.additional-settings.text-splitter.description")}
    >
      <ColumnLayout columns={2}>
        {parameters.map(renderField)}
      </ColumnLayout>
    </FormField>
  );
}
