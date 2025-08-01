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

export function ChunkSelectorField(props: ChunkSelectorProps) {
  const { t } = useTranslation();
  
  const rawParameterSpecs = props.chunkingStrategy?.parameters;
  if (!rawParameterSpecs) {
    return null;
  }

  let parsedParameterSpecs;
  try {
    parsedParameterSpecs = JSON.parse(rawParameterSpecs);
  } catch (error) {
    console.error("Failed to parse the chunking strategy parameter specs: ", error);
    return null;
  }

  // ---------------------------------------------------------------------------

  // 각 파라미터에 대한 입력 필드를 렌더링하는 함수
  const renderField = (paramSpec: ChunkingStrategyParameterSpec) => {
    const selectedChunkingStrategy = props.data.selectedChunkingStrategy;

    // e.g. chunk_size -> chunkSize
    const paramName = snakeToCamel(paramSpec.name);
    // e.g. chunk_size -> Chunk Size
    const paramLabel = snakeToLabel(paramSpec.name);
    
    // _map: 현재 선택된 청킹 전략에 대한 파라미터 값들을 가지고 있음
    const _map = props.data.allChunkingStrategyParameters[selectedChunkingStrategy];
    const paramValue = _map[paramName] ?? paramSpec.default;
    
    return (
      <FormField 
        key={paramName}
        label={paramLabel}
        description={paramSpec.description}
        errorText={props.errors[paramName]}
      >
        <Input
          type={paramSpec.type === 'int' || paramSpec.type === 'float' ? 'number' : 'text'}
          disabled={props.submitting}
          value={paramValue?.toString() || ''}
          onChange={({ detail: { value } }) => {
            const parsedValue =
              paramSpec.type === 'int' ? parseInt(value) :
              paramSpec.type === 'float' ? parseFloat(value) :
              value;

            console.log("props.data.allChunkingStrategyParameters: ", props.data.allChunkingStrategyParameters);

            const allChunkingStrategyParameters = props.data.allChunkingStrategyParameters;
            // update the parameter value
            allChunkingStrategyParameters[selectedChunkingStrategy][paramName] = parsedValue;

            props.onChange({
              [paramName]: parsedValue,  // TODO 제거
              "allChunkingStrategyParameters": allChunkingStrategyParameters,
            });
          }}
        />
      </FormField>
    );
  };

  // ---------------------------------------------------------------------------

  return (
    <FormField
      label={t("rag.page.create-workspace.form.common.additional-settings.text-splitter.label")}
      stretch={true}
      description={t("rag.page.create-workspace.form.common.additional-settings.text-splitter.description")}
    >
      <ColumnLayout columns={2}>
        {parsedParameterSpecs.map(renderField)}
      </ColumnLayout>
    </FormField>
  );
}

const snakeToCamel = (str: string): string => str.replace(/_([a-z])/g, (_, letter) => letter.toUpperCase());
// const camelToSnake = (str: string): string => str.replace(/[A-Z]/g, letter => `_${letter.toLowerCase()}`);
const snakeToLabel = (str: string): string => str.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
// const labelToSnake = (str: string): string => str.toLowerCase().replace(/\s+/g, '_');
