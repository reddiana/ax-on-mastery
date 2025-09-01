import * as cdk from "aws-cdk-lib";
import * as iam from "aws-cdk-lib/aws-iam";
import * as ecr from "aws-cdk-lib/aws-ecr";
import * as ecr_assets from "aws-cdk-lib/aws-ecr-assets";
import * as lambda from "aws-cdk-lib/aws-lambda";
import * as logs from "aws-cdk-lib/aws-logs";
import { Construct } from "constructs";
import * as path from "path";
import * as fs from "fs";
import { Shared } from "../shared";
import { SystemConfig } from "../shared/types";

export interface GuardrailsProps {
  readonly config: SystemConfig;
  readonly shared: Shared;
}

export class Guardrails extends Construct {
  constructor(scope: Construct, id: string, props: GuardrailsProps) {
    super(scope, id);

    if (props.config.guardrailsAI?.enabled) {
      // // ECR 리포지터리 생성
      // const guardrailsRepo = new ecr.Repository(this, "GuardrailsRepo", {
      //   repositoryName: "ax-on-mastery-guardrails",
      //   removalPolicy: cdk.RemovalPolicy.DESTROY,
      //   imageScanOnPush: true
      // });

      // 임시 빌드 디렉토리 생성
      const buildDir = path.join(__dirname, "./.build");
      
      // 빌드 디렉토리 정리 및 생성
      if (fs.existsSync(buildDir)) {
        fs.rmSync(buildDir, { recursive: true, force: true });
      }
      fs.mkdirSync(buildDir, { recursive: true });

      // genai_core 모듈 복사
      const genaiCorePath = path.join(__dirname, "../shared/layers/python-sdk/python/genai_core");
      const destGenaiCorePath = path.join(buildDir, "genai_core")
      fs.cpSync(genaiCorePath, destGenaiCorePath, { recursive: true });

      // "functions" 디렉토리 내용 복사
      const functionsPath = path.join(__dirname, "./functions");
      const destFunctionsPath = path.join(buildDir, "functions");
      fs.cpSync(functionsPath, destFunctionsPath, { recursive: true });

      // Docker image asset 생성
      const guardrailsImage = new ecr_assets.DockerImageAsset(this, "GuardrailsImage", {
        directory: buildDir,
        file: "functions/Dockerfile.guardrails",
        // buildArgs: {
        //   GUARDRAILS_AI_TOKEN: "RESERVED"
        // },
        platform: ecr_assets.Platform.LINUX_AMD64
      });

      // Container 이미지 기반 Lambda 함수 생성
      const guardrailsFunction = new lambda.DockerImageFunction(
        this,
        "GuardrailsFunction",
        {
          vpc: props.shared.vpc,
          code: lambda.DockerImageCode.fromEcr(guardrailsImage.repository, {
            tagOrDigest: guardrailsImage.assetHash
          }),
          description: "Guardrails Lambda Function (Container)",
          // runtime: props.shared.pythonRuntime,
          architecture: props.shared.lambdaArchitecture,
          // handler: "index.lambda_handler",
          timeout: cdk.Duration.minutes(5),
          memorySize: 2048,
          logRetention: props.config.logRetention ?? logs.RetentionDays.ONE_WEEK,
          loggingFormat: lambda.LoggingFormat.JSON,
          environment: {
            ...props.shared.defaultEnvironmentVariables,
            GUARDRAILS_TABLE_NAME: "GUARDRAILS_TABLE_RESERVED",
            CONFIG_PARAMETER_NAME: props.shared.configParameter.parameterName
          },
        }
      );

      // Provisioned Concurrency 고려할 것.
      // // 개발/스테이징 환경에서만 Provisioned Concurrency 사용
      // if (props.config.environment !== "production") {
      //   new lambda.ProvisionedConcurrencyConfig(
      //     this,
      //     "GuardrailsProvisionedConcurrency",
      //     {
      //       function: guardrailsFunction,
      //       provisionedConcurrentExecutions: 1,  // 최소 1개만
      //     }
      //   );
      // }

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

      // Config parameter (SSM) 권한
      props.shared.configParameter.grantRead(guardrailsFunction);

      // ECR Repository에 대한 권한
      guardrailsImage.repository.grantPull(guardrailsFunction);
    }
  }
}
