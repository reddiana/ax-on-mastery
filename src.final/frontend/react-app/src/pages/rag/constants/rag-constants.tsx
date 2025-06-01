import { useTranslation } from "react-i18next";

interface ChunkingStrategyMap {
  [key: string]: {
    text: string;
    description: string;
  };
}

export const CHUNKING_STRATEGIES = (): ChunkingStrategyMap => {
  const { t } = useTranslation();
  return {
    recursive: {
      text: t("rag.constants.chunking-strategy.recursive.text"),
      description: t("rag.constants.chunking-strategy.recursive.description"),
    },
    semantic: {
      text: t("rag.constants.chunking-strategy.semantic.text"),
      description: t("rag.constants.chunking-strategy.semantic.description"),
    },
  };
}
