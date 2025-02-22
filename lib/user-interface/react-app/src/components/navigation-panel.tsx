import {
  SideNavigation,
  SideNavigationProps,
} from "@cloudscape-design/components";
import useOnFollow from "../common/hooks/use-on-follow";
import { useNavigationPanelState } from "../common/hooks/use-navigation-panel-state";
import { AppContext } from "../common/app-context";
import { useContext, useState } from "react";
import { useTranslatedConstants } from "../common/constants";
import { useTranslation } from "react-i18next";
import { UserContext } from "../common/user-context";
import { UserRole } from "../common/types";

export default function NavigationPanel() {
  const appContext = useContext(AppContext);
  const userContext = useContext(UserContext);
  const onFollow = useOnFollow();
  const [navigationPanelState, setNavigationPanelState] =
    useNavigationPanelState();
  const { CHATBOT_NAME } = useTranslatedConstants();
  const { t } = useTranslation();
  const [items] = useState<SideNavigationProps.Item[]>(() => {
    const items: SideNavigationProps.Item[] = [];
    if (
      userContext.userRoles.includes(UserRole.ADMIN) ||
      userContext.userRoles.includes(UserRole.WORKSPACE_MANAGER)
    ) {
      const adminAndWorkspaceManagerItems: SideNavigationProps.Item[] = [
        {
          type: "link",
          text: `${t('navigation-panel.home')}`,
          href: "/",
        },
        {
          type: "section",
          text: `${t('navigation-panel.chatbot')}`,
          items: [
            { type: "link", text: `${t('navigation-panel.playground')}`, href: "/chatbot/playground" },
            {
              type: "link",
              text: `${t('navigation-panel.multichat-playground')}`,
              href: "/chatbot/multichat",
            },
            {
              type: "link",
              text: `${t('navigation-panel.ir-playground')}`,
              href: "/chatbot/ir",
            },
            {
              type: "link",
              text: `${t('navigation-panel.sessions')}`,
              href: "/chatbot/sessions",
            },
            {
              type: "link",
              text: `${t('navigation-panel.models')}`,
              href: "/chatbot/models",
            },
          ],
        },
      ];
      items.push(...adminAndWorkspaceManagerItems);

      if (appContext?.config.rag_enabled) {
        const crossEncodersItems: SideNavigationProps.Item[] = appContext?.config
          .cross_encoders_enabled
          ? [
            {
              type: "link",
              text: `${t('navigation-panel.cross-encoders')}`,
              href: "/rag/cross-encoders",
            },
          ]
          : [];

        items.push({
          type: "section",
          text: `${t('navigation-panel.rag')}`,
          items: [
            { type: "link", text: `${t('navigation-panel.dashboard')}`, href: "/rag" },
            {
              type: "link",
              text: `${t('navigation-panel.semantic-search')}`,
              href: "/rag/semantic-search",
            },
            { type: "link", text: `${t('navigation-panel.workspaces')}`, href: "/rag/workspaces" },
            {
              type: "link",
              text: `${t('navigation-panel.embeddings')}`,
              href: "/rag/embeddings",
            },
            ...crossEncodersItems,
            { type: "link", text: `${t('navigation-panel.engines')}`, href: "/rag/engines" },
          ],
        });
      }
    }

    if (userContext.userRoles.includes(UserRole.ADMIN)) {
      items.push({
        type: "section",
        text: "Admin",
        items: [
          {
            type: "link",
            text: "Applications",
            href: "/admin/applications",
          },
        ],
      });

      items.push(
        { type: "divider" },
        {
          type: "link",
          text: `${t('navigation-panel.documentations')}`,
          href: "https://github.com/shkim4u/ax-on-general-with-aws/",
          external: true,
        }
      );
    }

    return items;
  });

  const onChange = ({
    detail,
  }: {
    detail: SideNavigationProps.ChangeDetail;
  }) => {
    const sectionIndex = items.indexOf(detail.item);
    setNavigationPanelState({
      collapsedSections: {
        ...navigationPanelState.collapsedSections,
        [sectionIndex]: !detail.expanded,
      },
    });
  };

  return (
    <SideNavigation
      onFollow={onFollow}
      onChange={onChange}
      header={{ href: "/", text: CHATBOT_NAME }}
      items={items.map((value, idx) => {
        if (value.type === "section") {
          const collapsed =
            navigationPanelState.collapsedSections?.[idx] === true;
          value.defaultExpanded = !collapsed;
        }

        return value;
      })}
    />
  );
}
