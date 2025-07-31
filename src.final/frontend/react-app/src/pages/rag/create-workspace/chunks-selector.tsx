import { ColumnLayout, FormField, Input } from "@cloudscape-design/components";
import { useTranslation } from "react-i18next";
import { ChunkingStrategy } from "../../../API";
import { OpenSearchWorkspaceCreateInput } from "../../../common/types";

interface ChunkingStrategyParameterSpec {
  name: string;
  type: 'int' | 'float' | 'string';
  default: string | number;
  description: string;
}

interface ChunkSelectorProps {
  data: OpenSearchWorkspaceCreateInput;
  chunkingStrategy: ChunkingStrategy;
  submitting: boolean;
  onChange: (data: Partial<OpenSearchWorkspaceCreateInput>) => void;
  errors: Record<string, string | string[]>;
}

const snakeToCamel = (str: string): string => str.replace(/_([a-z])/g, (_, letter) => letter.toUpperCase());
// const camelToSnake = (str: string): string => str.replace(/[A-Z]/g, letter => `_${letter.toLowerCase()}`);
const snakeToLabel = (str: string): string => str.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
// const labelToSnake = (str: string): string => str.toLowerCase().replace(/\s+/g, '_');

export function ChunkSelectorField(props: ChunkSelectorProps) {
  const { t } = useTranslation();
  
  const chunkingStrategyParameters = props.chunkingStrategy?.parameters;
  if (!chunkingStrategyParameters) {
    return null;
  }

  let parameters;
  try {
    parameters = JSON.parse(chunkingStrategyParameters);
  } catch (error) {
    console.error("Failed to parse the chunking strategy parameters: ", error);
    return null;
  }

  // 각 파라미터에 대한 입력 필드를 렌더링하는 함수
  const renderField = (param: ChunkingStrategyParameterSpec) => {
    // e.g. chunk_size -> chunkSize
    const fieldName = snakeToCamel(param.name);
    
    const value =
      (props.data as unknown as Record<string, unknown>)[fieldName] ??
      param.default;
    
    return (
      <FormField 
        key={param.name}
        label={snakeToLabel(param.name)}
        description={param.description}
        errorText={props.errors[fieldName]}
      >
        <Input
          type={param.type === 'int' || param.type === 'float' ? 'number' : 'text'}
          disabled={props.submitting}
          value={value?.toString() || ''}
          onChange={({ detail: { value } }) => {
            let parsedValue: string | number = value;
            if (param.type === 'int') {
              parsedValue = parseInt(value);
            } else if (param.type === 'float') {
              parsedValue = parseFloat(value);
            }
            console.log("props.data.chunkingStrategyParameters: ", props.data.chunkingStrategyParameters);
            const chunkingStrategyParameters = props.data.chunkingStrategyParameters;
            chunkingStrategyParameters[props.data.chunkingStrategy][fieldName] = parsedValue;
            props.onChange({
              [fieldName]: parsedValue,
              "chunkingStrategyParameters": chunkingStrategyParameters,
            });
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
