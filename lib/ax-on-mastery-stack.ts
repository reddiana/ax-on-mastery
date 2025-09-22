import * as cdk from "aws-cdk-lib";
import { Construct } from "constructs";
import { SystemConfig, ModelInterface, Direction } from "./shared/types";
import { Authentication } from "./authentication";
import { Monitoring } from "./monitoring";
import { UserInterface } from "./user-interface";
import { Shared } from "./shared";
import { ChatBotApi } from "./chatbot-api";
import { RagEngines } from "./rag-engines";
import { Models } from "./models";
import { LangChainInterface } from "./model-interfaces/langchain";
import { IdeficsInterface } from "./model-interfaces/idefics";
import * as subscriptions from "aws-cdk-lib/aws-sns-subscriptions";
import * as sns from "aws-cdk-lib/aws-sns";
import * as iam from "aws-cdk-lib/aws-iam";
import * as lambda from "aws-cdk-lib/aws-lambda";
import * as cr from "aws-cdk-lib/custom-resources";
import { NagSuppressions } from "cdk-nag";
import { LogGroup } from "aws-cdk-lib/aws-logs";
import { SageMakerNotebook } from "./sagemaker-notebook";
import { Guardrails } from "./guardrails";
import { SecurityAddonsStack } from "./security-addons";

export interface AxOnMasteryStackProps extends cdk.StackProps {
  readonly config: SystemConfig;
}

export class AxOnMasteryStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props: AxOnMasteryStackProps) {
    super(scope, id, {
      description: "AWS-Samsung SDS AX-on-Mastery (aws-sds-axom-2025-002)",
      ...props,
    });

    const shared = new Shared(this, "Shared", { config: props.config });
    const authentication = new Authentication(
      this,
      "Authentication",
      props.config
    );

    // (Terraform conversion) Skipped for now.
    const models = new Models(this, "Models", {
      config: props.config,
      shared,
    });

    let ragEngines: RagEngines | undefined = undefined;
    if (props.config.rag.enabled) {
      ragEngines = new RagEngines(this, "RagEngines", {
        shared,
        config: props.config,
      });
    }

    const chatBotApi = new ChatBotApi(this, "ChatBotApi", {
      shared,
      config: props.config,
      ragEngines: ragEngines,
      userPool: authentication.userPool,
      modelsParameter: models.modelsParameter,
      models: models.models,
    });

    // Langchain Interface Construct
    // This is the model interface receiving messages from the websocket interface via the message topic
    // and interacting with the model via LangChain library
    const langchainModels = models.models.filter(
      (model) => model.interface === ModelInterface.LangChain
    );

    // (2025-08-14) KSH: 가드레일
    let guardrails: Guardrails | undefined = undefined;
    if (props.config.internalGuardrails?.enabled) {
      guardrails = new Guardrails(this, "Guardrails", {
        shared,
        config: props.config,
      });
    }

    // check if any deployed model requires langchain interface or if bedrock is enabled from config
    let langchainInterface: LangChainInterface | undefined;
    // (Terrafom conversion) langchainModels.length == 0 but, bedrock is enabled.
    if (langchainModels.length > 0 || props.config.bedrock?.enabled) {
      langchainInterface = new LangChainInterface(this, "LangchainInterface", {
        shared,
        config: props.config,
        ragEngines,
        messagesTopic: chatBotApi.messagesTopic,
        sessionsTable: chatBotApi.sessionsTable,
        byUserIdIndex: chatBotApi.byUserIdIndex,
        applicationTable: chatBotApi.applicationTable,
        chatbotFilesBucket: chatBotApi.filesBucket,
        guardrailsLambdaFunction: guardrails?.guardrailsLambdaFunction,
        guardrailsLambdaFunctionAlias: guardrails?.guardrailsLambdaFunctionAlias
      });

      // Route all incoming messages targeted to langchain to the langchain model interface queue
      chatBotApi.messagesTopic.addSubscription(
        new subscriptions.SqsSubscription(langchainInterface.ingestionQueue, {
          filterPolicyWithMessageBody: {
            direction: sns.FilterOrPolicy.filter(
              sns.SubscriptionFilter.stringFilter({
                allowlist: [Direction.In],
              })
            ),
            modelInterface: sns.FilterOrPolicy.filter(
              sns.SubscriptionFilter.stringFilter({
                allowlist: [ModelInterface.LangChain],
              })
            ),
          },
        })
      );

      // (TODO) Terraform conversion check.
      for (const model of models.models) {
        if (model.interface === ModelInterface.LangChain) {
          langchainInterface.addSageMakerEndpoint(model);
        }
      }
    }

    // IDEFICS Interface Construct
    // This is the model interface receiving messages from the websocket interface via the message topic
    // and interacting with IDEFICS visual language models
    const ideficsModels = models.models.filter(
      (model) =>
        model.interface === ModelInterface.MultiModal &&
        model.name.toLocaleLowerCase().includes("idefics")
    );

    // (2025-03-14) KSH: 테라폼 전환 제외
    // check if any deployed model requires idefics interface
    let ideficsInterface;
    if (ideficsModels.length > 0) {
      ideficsInterface = new IdeficsInterface(this, "IdeficsInterface", {
        shared,
        config: props.config,
        messagesTopic: chatBotApi.messagesTopic,
        sessionsTable: chatBotApi.sessionsTable,
        byUserIdIndex: chatBotApi.byUserIdIndex,
        chatbotFilesBucket: chatBotApi.filesBucket,
      });

      // Route all incoming messages targeted to idefics to the idefics model interface queue
      chatBotApi.messagesTopic.addSubscription(
        new subscriptions.SqsSubscription(ideficsInterface.ingestionQueue, {
          filterPolicyWithMessageBody: {
            direction: sns.FilterOrPolicy.filter(
              sns.SubscriptionFilter.stringFilter({
                allowlist: [Direction.In],
              })
            ),
            modelInterface: sns.FilterOrPolicy.filter(
              sns.SubscriptionFilter.stringFilter({
                allowlist: [ModelInterface.MultiModal],
              })
            ),
          },
        })
      );

      for (const model of models.models) {
        // if model name contains idefics then add to idefics interface
        if (model.interface === ModelInterface.MultiModal) {
          ideficsInterface.addSageMakerEndpoint(model);
        }
      }
    }

    // (2025-03-14) KSH: 테라폼 전환 완료
    const userInterface = new UserInterface(this, "UserInterface", {
      shared,
      config: props.config,
      userPoolId: authentication.userPool.userPoolId,
      userPoolClient: authentication.userPoolClient,
      userPoolClientId: authentication.userPoolClient.userPoolClientId,
      api: chatBotApi,
      chatbotFilesBucket: chatBotApi.filesBucket,
      uploadBucket: ragEngines?.uploadBucket,
    });

    // (2025-03-14) KSH: 테라폼 전환 제외
    if (props.config.cognitoFederation?.enabled) {
      const oAuthParams = {
        scopes: [
          "email",
          "phone",
          "profile",
          "openid",
          "aws.cognito.signin.user.admin",
        ],
        customProviderName: props.config.cognitoFederation?.customProviderName,
        customProviderType: props.config.cognitoFederation?.customProviderType,
        callbackUrls: [`https://${userInterface.publishedDomain}`],
        logoutUrls: [`https://${userInterface.publishedDomain}`],
      };

      const lambdaInvokePolicyStatement = new iam.PolicyStatement({
        actions: ["lambda:InvokeFunction"],
        resources: [authentication.updateUserPoolClient.functionArn],
      });

      // Create a Custom Resource to trigger the Lambda function
      const customResource = new cr.AwsCustomResource(
        this,
        "UpdateUserPoolClientCustomResource",
        {
          onUpdate: {
            service: "Lambda",
            action: "invoke",
            parameters: {
              FunctionName: authentication.updateUserPoolClient.functionName,
              Payload: JSON.stringify({
                oAuthV: oAuthParams,
              }),
            },
            physicalResourceId: cr.PhysicalResourceId.of(
              authentication.userPoolClient.userPoolClientId
            ),
          },
          policy: cr.AwsCustomResourcePolicy.fromStatements([
            lambdaInvokePolicyStatement,
          ]),
        }
      );

      // Ensure the custom resource is created after the UserPoolClient and userInterface and federated provider setup
      customResource.node.addDependency(authentication.updateUserPoolClient);
      customResource.node.addDependency(userInterface);
      if (props.config.cognitoFederation?.customProviderType == "OIDC") {
        customResource.node.addDependency(authentication.customOidcProvider);
      }
      if (props.config.cognitoFederation?.customProviderType == "SAML") {
        customResource.node.addDependency(authentication.customSamlProvider);
      }
    }

    // (2025-03-14) KSH: 테라폼 전환 제외
    const monitoringStack = new cdk.NestedStack(this, "MonitoringStack");
    const monitoringConstruct = new Monitoring(monitoringStack, "Monitoring", {
      shared,
      prefix: props.config.prefix,
      advancedMonitoring: props.config.advancedMonitoring === true,
      appsycnApi: chatBotApi.graphqlApi,
      appsyncResolversLogGroups: chatBotApi.resolvers.map((r) => {
        return LogGroup.fromLogGroupName(
          monitoringStack,
          "Log" + r.node.id,
          "/aws/lambda/" + r.functionName
        );
      }),
      llmRequestHandlersLogGroups: [
        ideficsInterface?.requestHandler,
        langchainInterface?.requestHandler,
      ]
        .filter((i) => i)
        .map((r) => {
          return LogGroup.fromLogGroupName(
            monitoringStack,
            "Log" + (r as lambda.Function).node.id,
            "/aws/lambda/" + (r as lambda.Function).functionName
          );
        }),
      cloudFrontDistribution: userInterface.cloudFrontDistribution,
      cognito: {
        userPoolId: authentication.userPool.userPoolId,
        clientId: authentication.userPoolClient.userPoolClientId,
      },
      tables: [
        chatBotApi.sessionsTable,
        chatBotApi.applicationTable,
        ...(ragEngines
          ? [ragEngines.workspacesTable, ragEngines.documentsTable]
          : []),
      ],
      sqs: [
        chatBotApi.outBoundQueue,
        ...(ideficsInterface ? [ideficsInterface.ingestionQueue] : []),
        ...(langchainInterface ? [langchainInterface.ingestionQueue] : []),
      ],
      aurora: ragEngines?.auroraPgVector?.database,
      opensearch: ragEngines?.openSearchVector?.openSearchCollection,
      kendra: ragEngines?.kendraRetrieval?.kendraIndex,
      buckets: [chatBotApi.filesBucket],
      ragFunctionProcessing: [
        ...(ragEngines ? [ragEngines.dataImport.rssIngestorFunction] : []),
      ],
      ragImportStateMachineProcessing: [
        ...(ragEngines
          ? [
              ragEngines.dataImport.fileImportWorkflow,
              ragEngines.dataImport.websiteCrawlingWorkflow,
            ]
          : []),
      ],
      ragEngineStateMachineProcessing: [
        ...(ragEngines
          ? [
              ragEngines.auroraPgVector?.createAuroraWorkspaceWorkflow,
              ragEngines.openSearchVector?.createOpenSearchWorkspaceWorkflow,
              ragEngines.kendraRetrieval?.createKendraWorkspaceWorkflow,
              ragEngines.deleteDocumentWorkflow,
              ragEngines.deleteWorkspaceWorkflow,
            ]
          : []),
      ],
    });

    if (monitoringConstruct.compositeAlarmTopic) {
      new cdk.CfnOutput(this, "CompositeAlarmTopicOutput", {
        key: "CompositeAlarmTopicOutput",
        value: monitoringConstruct.compositeAlarmTopic.topicName,
      });
    }

    // 2025.03.25 - add by sunghyo
    if (props.config.sagemakerNotebook?.enabled) {
      new SageMakerNotebook(this, "SageMakerNotebook", {
        instanceType: props.config.sagemakerNotebook?.instanceType,
        volumeSizeInGb: props.config.sagemakerNotebook?.volumeSizeInGb,
      });
    }

    // (2025-09-22) KSH: Security Addons including Amazon Verified Permissions.
    if (props.config.securityAddons?.enabled) {
      const securityAddonsNestedStack = new cdk.NestedStack(this, "SecurityAddonsNestedStack");
      const securityAddonsStack = new SecurityAddonsStack(
        securityAddonsNestedStack,
        "SecurityAddonsStack", {
        config: props.config,
        shared: shared
      });
    }

    /**
     * CDK NAG suppression
     */
    NagSuppressions.addResourceSuppressionsByPath(
      this,
      [
        `/${this.stackName}/Custom::CDKBucketDeployment8693BB64968944B69AAFB0CC9EB8756C1024MiB/Resource`,
      ],
      [
        {
          id: "AwsSolutions-L1",
          reason: "Lambda function created implicitly by CDK.",
        },
      ]
    );
    NagSuppressions.addResourceSuppressionsByPath(
      this,
      [
        `/${this.stackName}/Authentication/UserPool/smsRole/Resource`,
        // `/${this.stackName}/Custom::CDKBucketDeployment8693BB64968944B69AAFB0CC9EB8756C/ServiceRole/DefaultPolicy/Resource`,
        `/${this.stackName}/Custom::CDKBucketDeployment8693BB64968944B69AAFB0CC9EB8756C1024MiB/ServiceRole/DefaultPolicy/Resource`,
        `/${this.stackName}/LogRetentionaae0aa3c5b4d4f87b02d85b201efdd8a/ServiceRole/Resource`,
        `/${this.stackName}/LogRetentionaae0aa3c5b4d4f87b02d85b201efdd8a/ServiceRole/DefaultPolicy/Resource`,

        // `/${this.stackName}/Custom::CDKBucketDeployment8693BB64968944B69AAFB0CC9EB8756C/ServiceRole/Resource`,
        `/${this.stackName}/Custom::CDKBucketDeployment8693BB64968944B69AAFB0CC9EB8756C1024MiB/ServiceRole/Resource`,
        `/${this.stackName}/ChatBotApi/ChatbotApi/proxyResolverFunction/ServiceRole/DefaultPolicy/Resource`,
        `/${this.stackName}/ChatBotApi/ChatbotApi/realtimeResolverFunction/ServiceRole/DefaultPolicy/Resource`,
        `/${this.stackName}/ChatBotApi/RestApi/GraphQLApiHandler/ServiceRole/Resource`,
        `/${this.stackName}/ChatBotApi/RestApi/GraphQLApiHandler/ServiceRole/DefaultPolicy/Resource`,
        `/${this.stackName}/ChatBotApi/Realtime/Resolvers/lambda-resolver/ServiceRole/Resource`,
        `/${this.stackName}/ChatBotApi/Realtime/Resolvers/lambda-resolver/ServiceRole/DefaultPolicy/Resource`,
        `/${this.stackName}/ChatBotApi/Realtime/Resolvers/outgoing-message-handler/ServiceRole/Resource`,
        `/${this.stackName}/ChatBotApi/Realtime/Resolvers/outgoing-message-handler/ServiceRole/DefaultPolicy/Resource`,
        ...(ideficsInterface
          ? [
              `/${this.stackName}/IdeficsInterface/MultiModalInterfaceRequestHandler/ServiceRole/DefaultPolicy/Resource`,
              `/${this.stackName}/IdeficsInterface/MultiModalInterfaceRequestHandler/ServiceRole/Resource`,
            ]
          : []),
        ...(langchainInterface
          ? [
              `/${this.stackName}/LangchainInterface/RequestHandler/ServiceRole/Resource`,
              `/${this.stackName}/LangchainInterface/RequestHandler/ServiceRole/DefaultPolicy/Resource`,
            ]
          : []),
        ...(ideficsModels.length > 0
          ? [
              `/${this.stackName}/IdeficsInterface/ChatbotFilesPrivateApi/CloudWatchRole/Resource`,
              `/${this.stackName}/IdeficsInterface/S3IntegrationRole/DefaultPolicy/Resource`,
            ]
          : []),
      ],
      [
        {
          id: "AwsSolutions-IAM4",
          reason: "IAM role implicitly created by CDK.",
        },
        {
          id: "AwsSolutions-IAM5",
          reason: "IAM role implicitly created by CDK.",
        },
      ]
    );

    if (ideficsModels.length > 0) {
      NagSuppressions.addResourceSuppressionsByPath(
        this,
        `/${this.stackName}/IdeficsInterface/ChatbotFilesPrivateApi/DeploymentStage.prod/Resource`,
        [
          {
            id: "AwsSolutions-APIG3",
            reason: "WAF not required due to configured Cognito auth.",
          },
        ]
      );
      NagSuppressions.addResourceSuppressionsByPath(
        this,
        [
          `/${this.stackName}/IdeficsInterface/ChatbotFilesPrivateApi/Default/{folder}/{key}/GET/Resource`,
        ],
        [
          { id: "AwsSolutions-APIG4", reason: "Private API within a VPC." },
          { id: "AwsSolutions-COG4", reason: "Private API within a VPC." },
        ]
      );
    }

    // RAG configuration
    if (props.config.rag.enabled) {
      NagSuppressions.addResourceSuppressionsByPath(
        this,
        [
          `/${this.stackName}/RagEngines/DataImport/FileImportBatchJob/FileImportJobRole/DefaultPolicy/Resource`,
          `/${this.stackName}/RagEngines/DataImport/WebCrawlerBatchJob/WebCrawlerJobRole/DefaultPolicy/Resource`,
          `/${this.stackName}/RagEngines/DataImport/FileImportBatchJob/FileImportContainer/ExecutionRole/DefaultPolicy/Resource`,
          `/${this.stackName}/RagEngines/DataImport/WebCrawlerBatchJob/WebCrawlerContainer/ExecutionRole/DefaultPolicy/Resource`,
          `/${this.stackName}/RagEngines/DataImport/FileImportWorkflow/FileImportStateMachine/Role/DefaultPolicy/Resource`,
          `/${this.stackName}/RagEngines/DataImport/WebsiteCrawlingWorkflow/WebsiteCrawling/Role/DefaultPolicy/Resource`,
          `/${this.stackName}/RagEngines/DataImport/UploadHandler/ServiceRole/Resource`,
          `/${this.stackName}/RagEngines/DataImport/UploadHandler/ServiceRole/DefaultPolicy/Resource`,
          `/${this.stackName}/RagEngines/Workspaces/DeleteWorkspace/DeleteWorkspaceFunction/ServiceRole/Resource`,
          `/${this.stackName}/RagEngines/Workspaces/DeleteWorkspace/DeleteWorkspaceFunction/ServiceRole/DefaultPolicy/Resource`,
          `/${this.stackName}/RagEngines/Workspaces/DeleteWorkspace/DeleteWorkspace/Role/DefaultPolicy/Resource`,
          `/${this.stackName}/RagEngines/Workspaces/DeleteDocument/DeleteDocumentFunction/ServiceRole/Resource`,
          `/${this.stackName}/RagEngines/Workspaces/DeleteDocument/DeleteDocumentFunction/ServiceRole/DefaultPolicy/Resource`,
          `/${this.stackName}/RagEngines/Workspaces/DeleteDocument/DeleteDocument/Role/DefaultPolicy/Resource`,
          `/${this.stackName}/BucketNotificationsHandler050a0587b7544547bf325f094a3db834/Role/Resource`,
          `/${this.stackName}/BucketNotificationsHandler050a0587b7544547bf325f094a3db834/Role/DefaultPolicy/Resource`,
          `/${this.stackName}/RagEngines/DataImport/RssSubscription/RssIngestor/ServiceRole/Resource`,
          `/${this.stackName}/RagEngines/DataImport/RssSubscription/RssIngestor/ServiceRole/DefaultPolicy/Resource`,
          `/${this.stackName}/RagEngines/DataImport/RssSubscription/triggerRssIngestorsFunction/ServiceRole/Resource`,
          `/${this.stackName}/RagEngines/DataImport/RssSubscription/triggerRssIngestorsFunction/ServiceRole/DefaultPolicy/Resource`,
          `/${this.stackName}/RagEngines/DataImport/RssSubscription/crawlQueuedRssPostsFunction/ServiceRole/Resource`,
          `/${this.stackName}/RagEngines/DataImport/RssSubscription/crawlQueuedRssPostsFunction/ServiceRole/DefaultPolicy/Resource`,
        ],
        [
          {
            id: "AwsSolutions-IAM4",
            reason: "IAM role implicitly created by CDK.",
          },
          {
            id: "AwsSolutions-IAM5",
            reason: "IAM role implicitly created by CDK.",
          },
        ]
      );

      if (ragEngines?.sageMakerRagModels?.model) {
        NagSuppressions.addStackSuppressions(this, [
          {
            id: "AwsSolutions-SF1",
            reason: "SFN implicitly created by CDK.",
          },
          {
            id: "AwsSolutions-SF2",
            reason: "SFN implicitly created by CDK.",
          },
          {
            id: "AwsSolutions-IAM4",
            reason: "IAM role implicitly created by CDK.",
          },
          {
            id: "AwsSolutions-IAM5",
            reason: "IAM role implicitly created by CDK.",
          },
        ]);
        // NagSuppressions.addResourceSuppressionsByPath(
        //   this,
        //   [
        //     `/${this.stackName}/RagEngines/SageMaker/Model/Multi821B6/CodeBuildRole/DefaultPolicy/Resource`,
        //     `/${this.stackName}/RagEngines/SageMaker/Model/Multi821B6/OnEventHandler/ServiceRole/Resource`,
        //     `/${this.stackName}/RagEngines/SageMaker/Model/Multi821B6/IsCompleteHandler/ServiceRole/Resource`,
        //     `/${this.stackName}/RagEngines/SageMaker/Model/Multi821B6/Provider/framework-onEvent/ServiceRole/Resource`,
        //     `/${this.stackName}/RagEngines/SageMaker/Model/Multi821B6/Provider/framework-onEvent/ServiceRole/DefaultPolicy/Resource`,
        //     `/${this.stackName}/RagEngines/SageMaker/Model/Multi821B6/Provider/framework-isComplete/ServiceRole/Resource`,
        //     `/${this.stackName}/RagEngines/SageMaker/Model/Multi821B6/Provider/framework-isComplete/ServiceRole/DefaultPolicy/Resource`,
        //     `/${this.stackName}/RagEngines/SageMaker/Model/Multi821B6/Provider/framework-onTimeout/ServiceRole/Resource`,
        //     `/${this.stackName}/RagEngines/SageMaker/Model/Multi821B6/Provider/framework-onTimeout/ServiceRole/DefaultPolicy/Resource`,
        //     `/${this.stackName}/RagEngines/SageMaker/Model/Multi821B6/Provider/waiter-state-machine/Role/DefaultPolicy/Resource`,
        //     `/${this.stackName}/RagEngines/SageMaker/Model/Multi821B6/Provider/waiter-state-machine/Resource`,
        //     `/${this.stackName}/RagEngines/SageMaker/Model/Multi821B6/SageMakerExecutionRole/DefaultPolicy/Resource`,
        //   ],
        //   [
        //     {
        //       id: "AwsSolutions-SF1",
        //       reason: "SFN implicitly created by CDK.",
        //     },
        //     {
        //       id: "AwsSolutions-SF2",
        //       reason: "SFN implicitly created by CDK.",
        //     },
        //     {
        //       id: "AwsSolutions-IAM4",
        //       reason: "IAM role implicitly created by CDK.",
        //     },
        //     {
        //       id: "AwsSolutions-IAM5",
        //       reason: "IAM role implicitly created by CDK.",
        //     },
        //   ]
        // );
      }
      if (props.config.rag.engines.aurora.enabled) {
        NagSuppressions.addResourceSuppressionsByPath(
          this,
          `/${this.stackName}/RagEngines/AuroraPgVector/AuroraDatabase/Secret/Resource`,
          [
            {
              id: "AwsSolutions-SMG4",
              reason: "Secret created implicitly by CDK.",
            },
          ]
        );
        NagSuppressions.addResourceSuppressionsByPath(
          this,
          [
            `/${this.stackName}/RagEngines/AuroraPgVector/DatabaseSetupFunction/ServiceRole/Resource`,
            `/${this.stackName}/RagEngines/AuroraPgVector/DatabaseSetupProvider/framework-onEvent/ServiceRole/Resource`,
            `/${this.stackName}/RagEngines/AuroraPgVector/DatabaseSetupProvider/framework-onEvent/ServiceRole/DefaultPolicy/Resource`,
            `/${this.stackName}/RagEngines/AuroraPgVector/CreateAuroraWorkspace/CreateAuroraWorkspaceFunction/ServiceRole/Resource`,
            `/${this.stackName}/RagEngines/AuroraPgVector/CreateAuroraWorkspace/CreateAuroraWorkspaceFunction/ServiceRole/DefaultPolicy/Resource`,
            `/${this.stackName}/RagEngines/AuroraPgVector/CreateAuroraWorkspace/CreateAuroraWorkspace/Role/DefaultPolicy/Resource`,
          ],
          [
            {
              id: "AwsSolutions-IAM4",
              reason: "IAM role implicitly created by CDK.",
            },
            {
              id: "AwsSolutions-IAM5",
              reason: "IAM role implicitly created by CDK.",
            },
          ]
        );
      }
      if (props.config.rag.engines.opensearch.enabled) {
        NagSuppressions.addResourceSuppressionsByPath(
          this,
          [
            `/${this.stackName}/RagEngines/OpenSearchVector/CreateOpenSearchWorkspace/CreateOpenSearchWorkspaceFunction/ServiceRole/Resource`,
            `/${this.stackName}/RagEngines/OpenSearchVector/CreateOpenSearchWorkspace/CreateOpenSearchWorkspaceFunction/ServiceRole/DefaultPolicy/Resource`,
            `/${this.stackName}/RagEngines/OpenSearchVector/CreateOpenSearchWorkspace/CreateOpenSearchWorkspace/Role/DefaultPolicy/Resource`,
          ],
          [
            {
              id: "AwsSolutions-IAM4",
              reason: "IAM role implicitly created by CDK.",
            },
            {
              id: "AwsSolutions-IAM5",
              reason: "IAM role implicitly created by CDK.",
            },
          ]
        );
      }
      if (props.config.rag.engines.kendra.enabled) {
        NagSuppressions.addResourceSuppressionsByPath(
          this,
          [
            `/${this.stackName}/RagEngines/KendraRetrieval/CreateKendraWorkspace/CreateKendraWorkspace/Role/DefaultPolicy/Resource`,
          ],
          [
            {
              id: "AwsSolutions-IAM4",
              reason: "IAM role implicitly created by CDK.",
            },
            {
              id: "AwsSolutions-IAM5",
              reason: "IAM role implicitly created by CDK.",
            },
          ]
        );
        if (props.config.rag.engines.kendra.createIndex) {
          NagSuppressions.addResourceSuppressionsByPath(
            this,
            [
              `/${this.stackName}/RagEngines/KendraRetrieval/KendraRole/DefaultPolicy/Resource`,
            ],
            [
              {
                id: "AwsSolutions-IAM5",
                reason:
                  "Access to all log groups required for CloudWatch log group creation.",
              },
            ]
          );
        }
      }
      // 2025.03.25 - add by sunghyo
      if (props.config.rag.engines.neo4j.enabled) {
        NagSuppressions.addResourceSuppressionsByPath(
          this,
          [
            `/${this.stackName}/RagEngines/Neo4jStack/Neo4jSecurityGroup/Resource`,
          ],
          [
            {
              id: "AwsSolutions-EC23",
              reason: "No need to encrypt.",
            },
          ]
        );
      }
      if (props.config.rag.engines.neo4j.enabled) {
        NagSuppressions.addResourceSuppressionsByPath(
          this,
          [`/${this.stackName}/RagEngines/Neo4jStack/Neo4jInstance/Resource`],
          [
            {
              id: "AwsSolutions-EC26",
              reason: "IAM role implicitly created by XXX.",
            },
            {
              id: "AwsSolutions-EC29",
              reason: "Do not use ASG.",
            },
          ]
        );
      }
    }

    if (props.config.sagemakerNotebook?.enabled) {
      NagSuppressions.addStackSuppressions(this, [
        {
          id: "AwsSolutions-SM1",
          reason: "No need to use VPC",
        },
        {
          id: "AwsSolutions-SM2",
          reason: "No need to encrypt.",
        },
        {
          id: "AwsSolutions-SM3",
          reason: "Have to have direct internet.",
        },
      ]);
    }

    // Implicitly created resources with changing paths
    NagSuppressions.addStackSuppressions(this, [
      {
        id: "CdkNagValidationFailure",
        reason: "Intrinstic function references.",
      },
    ]);
    // Lambda functions still using Python 3.11 even though latest runtime is 3.12. Can be removed after upgrade.
    NagSuppressions.addStackSuppressions(this, [
      {
        id: "AwsSolutions-L1",
        reason: "Not yet upgraded from Python 3.11 to 3.12.",
      },
    ]);

    if (props.config.privateWebsite) {
      const paths = [];
      for (
        let index = 0;
        index < shared.vpc.availabilityZones.length;
        index++
      ) {
        paths.push(
          `/${this.stackName}/UserInterface/PrivateWebsite/DescribeNetworkInterfaces-${index}/CustomResourcePolicy/Resource`
        );
      }
      paths.push(
        `/${this.stackName}/UserInterface/PrivateWebsite/describeVpcEndpoints/CustomResourcePolicy/Resource`
      );
      NagSuppressions.addResourceSuppressionsByPath(this, paths, [
        {
          id: "AwsSolutions-IAM5",
          reason:
            "Custom Resource requires permissions to Describe VPC Endpoint Network Interfaces",
        },
      ]);
      NagSuppressions.addResourceSuppressionsByPath(
        this,
        [
          `/${this.stackName}/AWS679f53fac002430cb0da5b7982bd2287/ServiceRole/Resource`,
        ],
        [
          {
            id: "AwsSolutions-IAM4",
            reason: "IAM role implicitly created by CDK.",
          },
        ]
      );
    }
    if (props.config.cognitoFederation?.enabled) {
      NagSuppressions.addResourceSuppressionsByPath(
        this,
        [
          `/${this.stackName}/AWS679f53fac002430cb0da5b7982bd2287/ServiceRole/Resource`,
        ],
        [
          {
            id: "AwsSolutions-IAM4",
            reason: "IAM role implicitly created by CDK.",
          },
        ]
      );
    }
  }
}
