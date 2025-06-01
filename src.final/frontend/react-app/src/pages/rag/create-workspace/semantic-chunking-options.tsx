import { useTranslation } from "react-i18next";
import { FormField, Input } from "@cloudscape-design/components";

interface SemanticChunkingOptionsProps {
  errors: Record<string, string | string[]>;
  data: { breakpointThresholdAmount: number };
  submitting: boolean;
  onChange: (data: Partial<{ breakpointThresholdAmount: number }>) => void;
}

export function SemanticChunkingOptionsField(props: SemanticChunkingOptionsProps) {
  const { t } = useTranslation();
  return (
    <FormField
      label={t("rag.page.create-workspace.form.common.additional-settings.text-splitter.semantic-chunking.label")}
      stretch={true}
      description={t("rag.page.create-workspace.form.common.additional-settings.text-splitter.semantic-chunking.description")}
    >
      {/*<div style={{ width: 'fit-content' }}>*/}
      {/*  <Container*/}
      {/*    // variant="stacked"*/}
      {/*    disableContentPaddings={true}*/}
      {/*    fitHeight={true}*/}
      {/*    media={{*/}
      {/*      content: (*/}
      {/*        <img src="/images/chunks-based-on-embedding-breakpoints.png" alt="placeholder" />*/}
      {/*      ),*/}
      {/*      width: 1000,*/}
      {/*      // width: 'fit-content',  // 또는 실제 이미지 크기에 맞는 픽셀 값*/}
      {/*      position: "top",*/}
      {/*    }}*/}
      {/*    // footer="test"*/}
      {/*  />*/}
      {/*</div>*/}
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
          Image Source: <a href="https://github.com/FullStackRetrieval-com/RetrievalTutorials/blob/main/tutorials/LevelsOfTextSplitting/5_Levels_Of_Text_Splitting.ipynb" target="_blank" rel="noopener noreferrer">
          https://github.com/FullStackRetrieval-com/RetrievalTutorials/blob/main/tutorials/LevelsOfTextSplitting/5_Levels_Of_Text_Splitting.ipynb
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
    </FormField>
  );
}
