import * as cdk from "aws-cdk-lib";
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

    if (props.shared.guardrailsLayer) {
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
    }
  }
}
