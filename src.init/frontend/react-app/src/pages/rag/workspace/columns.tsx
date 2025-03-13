import { Button, Link, StatusIndicator } from "@cloudscape-design/components";
import { RagDocumentType } from "../../../common/types";
import { useTranslatedConstants } from "../../../common/constants";
import { DateTime } from "luxon";
import { Utils } from "../../../common/utils";
import "../../../styles/app.scss";
import { Document } from "../../../API";
import { useTranslation } from "react-i18next";

const FILES_COLUMN_DEFINITIONS = () => {
  const { Labels } = useTranslatedConstants();
  const { t } = useTranslation();
  return [
    {
      id: "name",
      header: t("rag.page.workspaces.tab.files.columns.header.name"),
      cell: (item: Document) => item.path,
      isRowHeader: true,
    },
    {
      id: "status",
      header: t("rag.page.workspaces.tab.files.columns.header.status"),
      cell: (item: Document) => (
        <StatusIndicator type={Labels.statusTypeMap[item.status!]}>
          {Labels.statusMap[item.status!]}
        </StatusIndicator>
      ),
    },
    {
      id: "createdAt",
      header: t("rag.page.workspaces.tab.files.columns.header.upload-date"),
      cell: (item: Document) =>
        DateTime.fromISO(new Date(item.createdAt).toISOString()).toLocaleString(
          DateTime.DATETIME_SHORT
        ),
    },
    {
      id: "size",
      header: t("rag.page.workspaces.tab.files.columns.header.size"),
      cell: (item: Document) => Utils.bytesToSize(item.sizeInBytes!),
    },
  ];
}

const TEXTS_COLUMN_DEFINITIONS = () => {
  const { Labels } = useTranslatedConstants();
  const { t } = useTranslation();
  return [
    {
      id: "title",
      header: t("rag.page.workspaces.tab.texts.columns.header.title"),
      cell: (item: Document) => <>{Utils.textEllipsis(item.title ?? "", 100)}</>,
      isRowHeader: true,
    },
    {
      id: "status",
      header: t("rag.page.workspaces.tab.texts.columns.header.status"),
      cell: (item: Document) => (
        <StatusIndicator type={Labels.statusTypeMap[item.status!]}>
          {Labels.statusMap[item.status!]}
        </StatusIndicator>
      ),
    },
    {
      id: "createdAt",
      header: t("rag.page.workspaces.tab.texts.columns.header.upload-date"),
      cell: (item: Document) =>
        DateTime.fromISO(new Date(item.createdAt).toISOString()).toLocaleString(
          DateTime.DATETIME_SHORT
        ),
    },
  ];
}

const RSS_COLUMN_DEFINITIONS   = () => {
  const { Labels } = useTranslatedConstants();
  const { t } = useTranslation();
  return [
    {
      id: "title",
      header: t("rag.page.workspaces.tab.rss-feeds.columns.header.title"),
      cell: (item: Document) => (
        <Link href={item.workspaceId + "/rss/" + item.id + "/"}>
          {Utils.textEllipsis(item.title ?? "", 100)}
        </Link>
      ),
      isRowHeader: true,
    },
    {
      id: "path",
      header: t("rag.page.workspaces.tab.rss-feeds.columns.header.rss-feed-url"),
      cell: (item: Document) => <>{Utils.textEllipsis(item.path ?? "", 100)}</>,
      isRowHeader: true,
    },
    {
      id: "status",
      header: t("rag.page.workspaces.tab.rss-feeds.columns.header.rss-subscription-status"),
      cell: (item: Document) => (
        <StatusIndicator type={Labels.statusTypeMap[item.status!]}>
          {Labels.statusMap[item.status!]}
        </StatusIndicator>
      ),
    },
  ];
}

const QNA_COLUMN_DEFINITIONS = () => {
  const { Labels } = useTranslatedConstants();
  const { t } = useTranslation();
  return [
    {
      id: "title",
      header: t("rag.page.workspaces.tab.qnas.columns.header.title"),
      cell: (item: Document) => <>{Utils.textEllipsis(item.title ?? "", 100)}</>,
      isRowHeader: true,
    },
    {
      id: "status",
      header: t("rag.page.workspaces.tab.qnas.columns.header.status"),
      cell: (item: Document) => (
        <StatusIndicator type={Labels.statusTypeMap[item.status!]}>
          {Labels.statusMap[item.status!]}
        </StatusIndicator>
      ),
      isRowHeader: true,
    },
    {
      id: "createdAt",
      header: t("rag.page.workspaces.tab.qnas.columns.header.upload-date"),
      cell: (item: Document) =>
        DateTime.fromISO(new Date(item.createdAt).toISOString()).toLocaleString(
          DateTime.DATETIME_SHORT
        ),
      isRowHeader: true,
    },
  ];
}

const WEBSITES_COLUMN_DEFINITIONS = () => {
  const { Labels } = useTranslatedConstants();
  const { t } = useTranslation();
  return [
    {
      id: "name",
      header: t("rag.page.workspaces.tab.websites.columns.header.name"),
      cell: (item: Document) =>
        item.path!.length > 100
          ? item.path!.substring(0, 100) + "..."
          : item.path,
      isRowHeader: true,
    },
    {
      id: "status",
      header: t("rag.page.workspaces.tab.websites.columns.header.status"),
      cell: (item: Document) => (
        <StatusIndicator type={Labels.statusTypeMap[item.status!]}>
          {Labels.statusMap[item.status!]}
        </StatusIndicator>
      ),
    },
    {
      id: "subType",
      header: t("rag.page.workspaces.tab.websites.columns.header.type"),
      cell: (item: Document) => (
        <>{item.subType == "sitemap" ? "sitemap" : "website"}</>
      ),
      isRowHeader: true,
    },
    {
      id: "subDocuments",
      header: t("rag.page.workspaces.tab.websites.columns.header.pages"),
      cell: (item: Document) => item.subDocuments,
      isRowHeader: true,
    },
    {
      id: "createdAt",
      header: t("rag.page.workspaces.tab.websites.columns.header.upload-date"),
      cell: (item: Document) =>
        DateTime.fromISO(new Date(item.createdAt).toISOString()).toLocaleString(
          DateTime.DATETIME_SHORT
        ),
    },
  ];
}

export function getColumnDefinition(
  documentType: RagDocumentType,
  handleDelete: (document: Document) => Promise<void>
) {
  // eslint-disable-next-line react-hooks/rules-of-hooks
  const { t } = useTranslation();
  const commonColumns = [
    {
      id: "deleteButton",
      header: t("rag.page.workspaces.tab.common.columns.header.delete"),
      cell: (item: Document) => (
        <Button
          iconName="delete-marker"
          variant="icon"
          onClick={() => handleDelete(item)}
        />
      ),
    },
  ];
  switch (documentType) {
    case "file":
      return [...FILES_COLUMN_DEFINITIONS(), ...commonColumns];
    case "text":
      return [...TEXTS_COLUMN_DEFINITIONS(), ...commonColumns];
    case "qna":
      return [...QNA_COLUMN_DEFINITIONS(), ...commonColumns];
    case "website":
      return [...WEBSITES_COLUMN_DEFINITIONS(), ...commonColumns];
    case "rssfeed":
      return [...RSS_COLUMN_DEFINITIONS(), ...commonColumns];
    default:
      return [];
  }
}
