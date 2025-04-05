import { useContext, useEffect, useState } from "react";
import {
  ContentLayout,
  BreadcrumbGroup,
  StatusIndicator,
  SpaceBetween,
} from "@cloudscape-design/components";
import { CreateWorkspaceHeader } from "./create-workspace-header";
import { AppContext } from "../../../common/app-context";
import { ApiClient } from "../../../common/api-client/api-client";
import BaseAppLayout from "../../../components/base-app-layout";
import useOnFollow from "../../../common/hooks/use-on-follow";
import CreateWorkspaceOpenSearch from "./create-workspace-opensearch";
import CreateWorkspaceAurora from "./create-workspace-aurora";
import CreateWorkspaceKendra from "./create-workspace-kendra";
import CreateWorkspaceBedrockKB from "./create-workspace-kb";
import SelectEnginePanel from "./select-engine-panel";
import { useTranslatedConstants } from "../../../common/constants";
import { Utils } from "../../../common/utils";
import { useTranslation } from "react-i18next";

export default function CreateWorkspace() {
  const { t } = useTranslation();
  const { CHATBOT_NAME } = useTranslatedConstants();
  const onFollow = useOnFollow();
  const appContext = useContext(AppContext);
  const [engine, setEngine] = useState("");
  const [loading, setLoading] = useState(true);
  const [engines, setEngines] = useState<Map<string, boolean>>(new Map());

  useEffect(() => {
    if (!appContext?.config) return;

    (async () => {
      const apiClient = new ApiClient(appContext);
      try {
        const result = await apiClient.ragEngines.getRagEngines();
        console.log(result);
        const engineMap = new Map<string, boolean>();

        result.data!.listRagEngines.forEach((engine) => {
          engineMap.set(engine.id, engine.enabled);
        });

        if (result.data!.listRagEngines.length > 0) {
          if (engineMap.get("opensearch") === true) {
            setEngine("opensearch");
          } else if (engineMap.get("aurora") === true) {
            setEngine("aurora");
          } else if (engineMap.get("kendra") === true) {
            setEngine("kendra");
          }
        }

        setEngines(engineMap);
      } catch (error) {
        console.error(Utils.getErrorMessage(error));
      }

      setLoading(false);
    })();
  }, [appContext]);

  return (
    <BaseAppLayout
      breadcrumbs={
        <BreadcrumbGroup
          onFollow={onFollow}
          items={[
            {
              text: CHATBOT_NAME,
              href: "/",
            },
            {
              text: "RAG",
              href: "/rag",
            },
            {
              text: t("breadcrumb.workspaces"),
              href: "/rag/workspaces",
            },
            {
              text: t("breadcrumb.create-workspace"),
              href: "/rag/workspaces/create",
            },
          ]}
          expandAriaLabel="Show path"
          ariaLabel="Breadcrumbs"
        />
      }
      content={
        <ContentLayout header={<CreateWorkspaceHeader />}>
          <SpaceBetween size="l">
            <SelectEnginePanel
              engines={engines}
              engine={engine}
              setEngine={setEngine}
            />
            {loading && (
              <StatusIndicator type="loading">Loading</StatusIndicator>
            )}
            {engine === "aurora" && <CreateWorkspaceAurora />}
            {engine === "opensearch" && <CreateWorkspaceOpenSearch />}
            {engine === "kendra" && <CreateWorkspaceKendra />}
            {engine === "bedrock_kb" && <CreateWorkspaceBedrockKB />}
          </SpaceBetween>
        </ContentLayout>
      }
    />
  );
}
