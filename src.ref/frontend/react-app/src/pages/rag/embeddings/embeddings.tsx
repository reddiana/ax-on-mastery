import useOnFollow from "../../../common/hooks/use-on-follow";
import {
  BreadcrumbGroup,
  Button,
  Container,
  ContentLayout,
  Form,
  FormField,
  Header,
  SelectProps,
  SpaceBetween,
  StatusIndicator,
  ExpandableSection,
  Textarea,
  Multiselect,
  Toggle,
  Popover,
  HelpPanel,
  Link
} from "@cloudscape-design/components";
import BaseAppLayout from "../../../components/base-app-layout";
import { useContext, useEffect, useState } from "react";
import { ApiClient } from "../../../common/api-client/api-client";
import { AppContext } from "../../../common/app-context";
import { LoadingStatus } from "../../../common/types";
import { useForm } from "../../../common/hooks/use-form";
import { MetricsHelper } from "../../../common/helpers/metrics-helper";
import { MetricsMatrix } from "./metrics-matrix";
import { EmbeddingsModelHelper } from "../../../common/helpers/embeddings-model-helper";
import { Utils } from "../../../common/utils";
import { useTranslatedConstants } from "../../../common/constants";
import { Embedding, EmbeddingModel } from "../../../API";
import { Trans, useTranslation } from "react-i18next";

export default function Embeddings() {
  const { t } = useTranslation();
  const { CHATBOT_NAME } = useTranslatedConstants();
  const onFollow = useOnFollow();
  const appContext = useContext(AppContext);
  const [globalError, setGlobalError] = useState<string | undefined>(undefined);
  const [submitting, setSubmitting] = useState(false);
  const [pinFirstInput, setPinFirstInput] = useState(false);
  const [embeddingsModelStatus, setEmbeddingsModelsStatus] =
    useState<LoadingStatus>("loading");
  const [embeddingsModelsResults, setEmbeddingsModelsResults] = useState<
    EmbeddingModel[]
  >([]);
  const [embeddings, setEmbeddings] = useState<Embedding[] | null>(null);
  const [metricsMatrices, setMetricsMatrices] = useState<
    {
      embeddingsVector: number[][];
      embeddingModel: string;
      cosineSimilarity: number[][];
      cosineDistance: number[][];
      innerProduct: number[][];
      l2: number[][];
    }[]
  >([]);
  const [embeddingModels, setEmbeddingModels] = useState<string[]>([]);

  const { data, onChange, errors, validate } = useForm({
    initialValue: () => {
      const retValue: {
        embeddingsModel: SelectProps.Option | null;
        input: string[];
      } = {
        embeddingsModel: EmbeddingsModelHelper.getSelectOption(
          appContext?.config.default_embeddings_model
        ),
        input: [""],
      };

      return retValue;
    },
    validate: (form) => {
      const errors: Record<string, string | string[]> = {};

      for (let i = 0; i < form.input.length; i++) {
        const input = form.input[i];
        if (input.trim().length === 0) {
          errors.input = errors.input || [];
          if (Array.isArray(errors.input)) {
            errors.input[i] = "Input is required";
          }
        }

        if (input.trim().length > 10000) {
          errors.input = errors.input || [];
          if (Array.isArray(errors.input)) {
            errors.input[i] = "Max input length is 10000 characters";
          }
        }
      }

      return errors;
    },
  });

  useEffect(() => {
    if (!appContext?.config) return;

    (async () => {
      const apiClient = new ApiClient(appContext);
      try {
        const result = await apiClient.embeddings.getModels();

        setEmbeddingsModelsResults(result.data!.listEmbeddingModels!);
        setEmbeddingsModelsStatus("finished");
      } catch (error) {
        console.error(Utils.getErrorMessage(error));
        setGlobalError(Utils.getErrorMessage(error));
        setEmbeddingsModelsStatus("error");
      }
    })();
  }, [appContext]);

  const onLoadSampleData = () => {
    onChange({
      input: [
        "The dog chases the ball.",
        "A canine runs after a spherical object.",
        "The cat sleeps on the couch.",
        "An automobile is parked in the garage.",
        "The vehicle is stationary in a covered parking area.",
      ],
    });
  };

  const addInput = () => {
    const newInput = [...data.input];
    newInput.push("");
    onChange({ input: newInput });
  };

  const removeInput = (index: number) => {
    const newInput = [...data.input];
    newInput.splice(index, 1);
    onChange({ input: newInput });
  };

  const submitForm = async () => {
    if (!validate()) return;
    if (!appContext) return;

    setGlobalError(undefined);
    setSubmitting(true);
    setEmbeddings(null);

    const apiClient = new ApiClient(appContext);
    const results = embeddingModels.map((model) => {
      const { provider, name } = EmbeddingsModelHelper.parseValue(model);
      return apiClient.embeddings.getEmbeddings(
        provider,
        name,
        data.input.map((input) => input.trim()),
        "store"
      );
    });

    const matricesResults = [];
    try {
      await Promise.all(results);
      for (let i = 0; i < results.length; i++) {
        console.log(`getting results for ${i}`);
        const result = await results[i];

        const matrices = MetricsHelper.matrices(
          result.data!.calculateEmbeddings.map((x) => x!.vector)
        );
        console.log(` results ${i} OK`);
        matricesResults.push({
          embeddingModel: embeddingModels[i],
          embeddingsVector: result.data!.calculateEmbeddings.map(
            (x) => x!.vector
          ),
          ...matrices,
        });
      }
    } catch (error) {
      console.error(Utils.getErrorMessage(error));
      setGlobalError("Error while calculating embeddings");
    }
    console.log(`setting matrices - ${matricesResults.length}`);
    setMetricsMatrices(matricesResults);
    setSubmitting(false);
  };

  const embeddingsModelOptions = EmbeddingsModelHelper.getSelectOptions(
    appContext,
    embeddingsModelsResults
  );

  if (Utils.isDevelopment()) {
    console.log("re-render");
  }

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
              text: t("breadcrumb.embeddings"),
              href: "/rag/embeddings",
            },
          ]}
        />
      }
      content={
        <ContentLayout
          header={
            <Header
              variant="h1"
              description={t("rag.page.embeddings.description")}
            >
              {t("rag.page.embeddings.title")}
            </Header>
          }
        >
          <SpaceBetween size="l">
            <Form
              actions={
                <SpaceBetween
                  direction="horizontal"
                  size="l"
                  alignItems="center"
                >
                  {submitting && (
                    <StatusIndicator type="loading">{t("rag.page.embeddings.status.loading")}</StatusIndicator>
                  )}
                  <Button
                    data-testid="create"
                    data-locator="submit"
                    disabled={submitting || embeddingModels.length === 0}
                    variant="primary"
                    onClick={submitForm}
                  >
                    {t("rag.page.embeddings.button.generate")}
                  </Button>
                </SpaceBetween>
              }
              errorText={globalError}
            >
              <SpaceBetween size="l">
                <Container header={<Header variant="h1">{t("rag.page.embeddings.container.model.header")}</Header>}>
                  <SpaceBetween size="l">
                    <FormField
                      label={t("rag.page.embeddings.container.model.embeddings-models-label")}
                      errorText={errors.embeddingsModel}
                    >
                      <Multiselect
                        data-locator="select-model"
                        disabled={submitting}
                        statusType={embeddingsModelStatus}
                        selectedOptions={embeddingModels.map((em) => ({
                          label: EmbeddingsModelHelper.parseValue(em).name,
                          value: em,
                        }))}
                        loadingText={t("rag.page.embeddings.container.model.embeddings-models-loading")}
                        placeholder={t("rag.page.embeddings.container.model.embeddings-models-placeholder")}
                        options={embeddingsModelOptions}
                        onChange={({ detail }) => {
                          setEmbeddingModels(
                            detail.selectedOptions.map((s) => s.value!)
                          );
                        }}
                      />
                    </FormField>
                  </SpaceBetween>
                </Container>
                <Container header={<Header variant="h1">{t("rag.page.embeddings.container.inputs.header")}</Header>}>
                  <SpaceBetween size="l">
                    {data.input.map((input, index) => (
                      <FormField
                        key={index}
                        label={`${t("rag.page.embeddings.container.inputs.item-label.prefix")} ${index + 1}`}
                        errorText={errors.input?.[index]}
                        secondaryControl={
                          <Button
                            disabled={submitting || index === 0}
                            onClick={() => removeInput(index)}
                          >
                            {t("rag.page.embeddings.container.inputs.remove-input")}
                          </Button>
                        }
                        info={
                          index === 0 ? (
                            <Link onFollow={onLoadSampleData}>
                              {t("rag.page.embeddings.container.inputs.load-sample-data")}
                            </Link>
                          ) : undefined
                        }
                      >
                        <Textarea
                          data-locator={`input-${index}`}
                          disabled={submitting}
                          value={input}
                          onChange={({ detail }) => {
                            const newInput = [...data.input];
                            newInput[index] = detail.value;
                            onChange({ input: newInput });
                          }}
                        />
                      </FormField>
                    ))}
                    <Button
                      data-locator="add"
                      disabled={submitting || data.input.length >= 5}
                      onClick={addInput}
                    >
                      {t("rag.page.embeddings.container.inputs.add-new-input")}
                    </Button>
                  </SpaceBetween>
                </Container>
              </SpaceBetween>
            </Form>
            {
              //embeddings &&
              //embeddings.length > 1 &&
              metricsMatrices.length > 0 && (
                <SpaceBetween size="m">
                  <Toggle
                    checked={pinFirstInput}
                    data-locator="result-toggle"
                    onChange={({ detail }) => setPinFirstInput(detail.checked)}
                  >
                    {t("rag.page.embeddings.result.relative-to-the-first-input")}
                  </Toggle>

                  {metricsMatrices.map((m) => (
                    <Container
                      key={m.embeddingModel}
                      header={
                        <Header variant="h2">
                          {
                            EmbeddingsModelHelper.parseValue(m.embeddingModel)
                              .name
                          }
                        </Header>
                      }
                    >
                      <SpaceBetween size="xl">
                        <SpaceBetween size="xl" direction="horizontal">
                          {/* <FormField label="Cosine Distance">
                          <MetricsMatrix
                            values={m.cosineDistance}
                            min={1}
                            max={0}
                          />
                        </FormField> */}
                          <FormField label="Cosine Similarity">
                            <MetricsMatrix
                              values={m.cosineSimilarity}
                              min={0}
                              max={1}
                              pinFirstInput={pinFirstInput}
                            />
                          </FormField>
                          {/* <FormField label="Inner Product">
                          <MetricsMatrix values={m.innerProduct} min={0} max={1} pinFirstInput={pinFirstInput} />
                        </FormField> */}
                          <FormField label="Euclidean Distance (L2 Norm)">
                            <MetricsMatrix
                              values={m.l2}
                              min={1.3}
                              max={0}
                              pinFirstInput={pinFirstInput}
                            />
                          </FormField>
                        </SpaceBetween>
                        <ExpandableSection headerText="Embeddings vector">
                          <SpaceBetween size="xl">
                            {m.embeddingsVector?.map((embedding, index) => (
                              <FormField
                                key={index}
                                label={
                                  <>
                                    <Popover
                                      size="medium"
                                      position="top"
                                      triggerType="custom"
                                      dismissButton={false}
                                      content={
                                        <StatusIndicator type="success">
                                          Vector copied to clipboard
                                        </StatusIndicator>
                                      }
                                    >
                                      <Button
                                        variant="inline-icon"
                                        iconName="copy"
                                        onClick={() => {
                                          navigator.clipboard.writeText(
                                            JSON.stringify(embedding)
                                          );
                                        }}
                                      />
                                    </Popover>
                                    {`Input ${index + 1} [dimensions: ${
                                      embedding.length
                                    }, magnitude ${MetricsHelper.magnitude(
                                      embedding
                                    ).toFixed(2)}]`}
                                  </>
                                }
                              >
                                <Textarea
                                  rows={5}
                                  value={JSON.stringify(embedding)}
                                  readOnly={true}
                                />
                              </FormField>
                            ))}
                          </SpaceBetween>
                        </ExpandableSection>
                      </SpaceBetween>
                    </Container>
                  ))}
                </SpaceBetween>
              )
            }
            {embeddings && (
              <Container
                header={<Header variant="h2">Results</Header>}
              ></Container>
            )}
          </SpaceBetween>
        </ContentLayout>
      }
      info={
        <HelpPanel header={<Header variant="h3">{t("rag.page.embeddings.info.title")}</Header>}>
          <p>
            {t("rag.page.embeddings.info.paragraph-1")}
          </p>
          <p>
            <Trans
              i18nKey="rag.page.embeddings.info.paragraph-2"
              components={{
                Link1: <Link external href="https://en.wikipedia.org/wiki/Cosine_similarity" />,
                Link2: <Link  external  href="https://en.wikipedia.org/wiki/Norm_(mathematics)#Euclidean_norm" />
              }}
            />
          </p>
          <p>
            {t("rag.page.embeddings.info.paragraph-3")}
          </p>
        </HelpPanel>
      }
    />
  );
}
