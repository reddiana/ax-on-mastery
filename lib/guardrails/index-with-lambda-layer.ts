import * as cdk from "aws-cdk-lib";
import * as iam from "aws-cdk-lib/aws-iam";
import * as ecr from "aws-cdk-lib/aws-ecr";
import * as ecr_assets from "aws-cdk-lib/aws-ecr-assets";
import * as lambda from "aws-cdk-lib/aws-lambda";
import * as logs from "aws-cdk-lib/aws-logs";
import { Construct } from "constructs";
import * as path from "path";
import { Shared } from "../shared";
import { SystemConfig } from "../shared/types";

export interface GuardrailsProps {
  readonly config: SystemConfig;
  readonly shared: Shared;
}

export class Guardrails extends Construct {
  constructor(scope: Construct, id: string, props: GuardrailsProps) {
    super(scope, id);

    // if (props.shared.guardrailsLayer) {
    if (process.env.GUARDRAILS_AI_TOKEN) {
      // ECR 리포지터리 생성
      const guardrailsRepo = new ecr.Repository(this, "GuardrailsRepo", {
        repositoryName: "ax-on-mastery-guardrails",
        removalPolicy: cdk.RemovalPolicy.DESTROY,
        imageScanOnPush: true;
      });

      // Docker image asset 생성
      const guardrailsImage = new ecr_assets.DockerImageAsset(this, "GuardrailsImage", {
        directory: path.join(__dirname, "./functions"),
        buildArgs: {
          GUARDRAILS_AI_TOKEN: props.config.guard
        }
      });

      const guardrailsFunction = new lambda.Function(
        this,
        "GuardrailsFunction",
        {
          vpc: props.shared.vpc,
          code: props.shared.sharedCode.bundleWithLambdaAsset(
            path.join(__dirname, "./functions")
          ),
          description: "Guardrails Lambda Function",
          runtime: props.shared.pythonRuntime,
          architecture: props.shared.lambdaArchitecture,
          handler: "index.lambda_handler",
          layers: [props.shared.powerToolsLayer, props.shared.guardrailsLayer],
          timeout: cdk.Duration.minutes(5),
          memorySize: 512,
          logRetention: props.config.logRetention ?? logs.RetentionDays.ONE_WEEK,
          loggingFormat: lambda.LoggingFormat.JSON,
          environment: {
            ...props.shared.defaultEnvironmentVariables,
            GUARDRAILS_TABLE_NAME: "GUARDRAILS_TABLE_RESERVED",
          },
        }
      );
      guardrailsFunction.addToRolePolicy(
        new iam.PolicyStatement({
          actions: [
            "bedrock:InvokeModel",
            "bedrock:ApplyGuardrail",
            "bedrock:InvokeModelWithResponseStream",
          ],
          resources: ["*"],
        })
      );
      if (props.config.bedrock?.roleArn) {
        guardrailsFunction.addToRolePolicy(
          new iam.PolicyStatement({
            actions: ["sts:AssumeRole"],
            resources: [props.config.bedrock.roleArn],
          })
        );
      }
    }
  }
}
