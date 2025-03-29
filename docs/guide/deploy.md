# 배포

## 환경 설정

솔루션 배포를 위해 3가지 방법을 사용할 수 있습니다:

1. [AWS Cloud9](#aws-cloud9) (권장)
2. [Github Codespaces](#github-codespaces)
3. [로컬 머신](#로컬-머신)

### AWS Cloud9

[AWS Cloud9](https://aws.amazon.com/cloud9/)를 사용한 배포를 권장합니다.

[Cloud9 콘솔](https://console.aws.amazon.com/cloud9control/home?#/create/)을 사용하여 새로운 Cloud9 인스턴스를 생성하세요. 인스턴스 생성 시 다음 값들을 사용하세요:

- 인스턴스 유형으로 `m5.large` 이상 선택
- 플랫폼으로 `Ubuntu Server 22.04 LTS` 선택

Cloud9 인스턴스와 함께 생성되는 기본 EBS 볼륨이 너무 작으므로 최소 100GB로 증가시켜야 합니다.
이를 위해 Cloud9 터미널에서 다음 명령어를 실행하세요:

```
# (주의) 아래 리포지터리 경로 및 이름은 달라질 수 있습니다. 진행자의 안내에 따라 진행해 주세요.
git clone https://github.com/shkim4u/ax-on-general-with-aws.git
cd ax-on-general-with-aws/
chmod +x scripts/cloud9-resize.sh
./scripts/cloud9-resize.sh
```

자세한 내용은 [환경 크기 조정](https://docs.aws.amazon.com/cloud9/latest/user-guide/move-environment.html#move-environment-resize) 문서를 참조하세요.

이제 [배포](#배포) 섹션으로 진행할 수 있습니다.

### Github Codespaces

[GitHub Codespaces](https://github.com/features/codespaces)를 사용하여 솔루션을 배포하려면 다음이 필요합니다:

1. [AWS 계정](https://aws.amazon.com/premiumsupport/knowledge-center/create-and-activate-aws-account/)
2. **AdministratorAccess** 정책이 부여된 [IAM 사용자](https://console.aws.amazon.com/iamv2/home?#/users/create) (프로덕션 환경에서는 필요한 권한만 제한적으로 부여하는 것을 권장합니다)

사용자 생성 후 `Access Key ID`와 `Secret Access Key`를 메모해 두세요.

다음으로, 아래 버튼을 클릭하여 Codespaces 환경을 여세요.

[![GitHub Codespaces에서 열기](https://github.com/codespaces/badge.svg)](https://codespaces.new/shkim4u/ax-on-general-with-aws)

Codespaces 터미널에서 다음 명령어를 실행하여 AWS 자격 증명을 설정하세요:

```shell
aws configure
```

```shell
AWS Access Key ID [None]: <위에서 생성한 IAM 사용자의 access key>
AWS Secret Access Key [None]: <위에서 생성한 IAM 사용자의 secret access key>
Default region name: <솔루션을 배포할 리전>
Default output format: json
```

이제 배포 준비가 완료되었으며, [배포 섹션의 3단계](#배포-종속성-설치)로 진행할 수 있습니다.

### 로컬 머신

로컬 머신을 사용하는 경우, 환경이 다음 전제 조건을 충족하는지 확인하세요:

다음 항목들이 필요합니다:

1. [AWS 계정](https://aws.amazon.com/premiumsupport/knowledge-center/create-and-activate-aws-account/)
2. **AdministratorAccess** 정책이 부여된 [IAM 사용자](https://console.aws.amazon.com/iamv2/home?#/users/create) (프로덕션 환경에서는 필요한 권한만 제한하는 것을 권장)
3. [NodeJS 18 또는 20](https://nodejs.org/en/download/) 설치

   - [`nvm`](https://github.com/nvm-sh/nvm)을 사용하는 경우 다음 명령어를 실행할 수 있습니다
     ```
     nvm install 18 && nvm use 18
     ```
     또는
     ```
     nvm install 20 && nvm use 20
     ```

4. [AWS CLI](https://aws.amazon.com/cli/) 설치 및 AWS 계정으로 구성
5. [AWS CDK CLI](https://docs.aws.amazon.com/cdk/latest/guide/getting_started.html) 설치
6. [Docker](https://docs.docker.com/get-docker/) 설치
   - 참고: [`buildx`](https://github.com/docker/buildx)도 필요합니다. Windows와 macOS의 경우 `buildx`는 [Docker Desktop](https://docs.docker.com/desktop/)에 [포함](https://github.com/docker/buildx#windows-and-macos)되어 있습니다
7. [Python 3+](https://www.python.org/downloads/) 설치

## 배포

시작하기 전에 [주의사항](../documentation/precautions.md)과 [보안](../documentation/vulnerability-scanning.md) 페이지를 읽어보세요.

**1단계.** 리포지토리를 복제합니다.

> ⚠️ **(참고)**<br>
> 아래 리포지터리 경로 및 이름을 달라질 수 있습니다. 진행자에 안내에 따라 진행해 주세요.

```bash
git clone https://github.com/shkim4u/ax-on-general-with-aws
```

**2단계.** 복제된 리포지토리로 이동합니다.

```bash
cd ax-on-general-with-aws
```

**3단계.** 프로젝트 종속성을 설치하고 프로젝트를 빌드합니다.

```bash
npm ci && npm run build
```

**4단계.** (선택사항) 단위 테스트를 실행합니다

```bash
npm run test && pip install -r pytest_requirements.txt && pytest tests
```

**5단계.** (선택 사항) 완료되면 필요한 기능을 설정하기 위해 구성 명령어를 실행합니다:

```bash
npm run config
```

다음과 같은 솔루션의 다양한 측면을 구성하라는 메시지가 표시됩니다:

- 활성화할 LLM 또는 MLM ([활성화된](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html) Bedrock 제공 모든 모델과 SageMaker 호스팅 Idefics, FalconLite, Mistral 등 지원)
- RAG 시스템 설정: 엔진 선택 (예: Aurora w/ pgvector, OpenSearch, Kendra)
- 임베딩 선택
- 웹사이트와 백엔드의 접근성을 VPC로 제한 (비공개 챗봇)
- 기존 Amazon Kendra 인덱스를 RAG 소스로 추가

완료되면 구성을 생성하거나 업데이트하기 위해 'Y'로 답하세요.

![sample](./assets/magic-config-sample.gif "CLI sample")

구성이 `bin/config.json`에 저장됩니다. 필요한 경우 `npm run config` 명령어를 다시 실행하여 `config.json`을 업데이트할 수 있습니다.

**6단계.** (선택사항) 대상 계정과 리전에서 AWS CDK 부트스트랩을 실행합니다.

> **참고**: 이 계정과 리전 조합에서 AWS CDK를 처음 사용하는 경우 필요합니다. ([CDK 부트스트래핑에 대한 자세한 정보](https://docs.aws.amazon.com/cdk/latest/guide/cli.html#cli-bootstrap)).

```bash
npm run cdk bootstrap aws://{targetAccountId}/{targetRegion}
```

이제 다음 명령어로 배포할 수 있습니다:

```bash
npx cdk deploy --require-approval never
```

> **참고**: 이 단계의 소요 시간은 배포하는 구성요소에 따라 크게 달라질 수 있습니다.

선택한 리전의 [CloudFormation 콘솔](https://console.aws.amazon.com/cloudformation/home)에서 CDK 배포 진행 상황을 확인할 수 있습니다.

**7단계.** 배포가 완료되면 `User Interface`, `User Pool`, 그리고 [3P 모델 제공자](#3p-모델-제공자)와 상호작용하려는 경우 3P 모델 제공자에 접근하기 위한 `API_KEYS`를 저장할 `Secret`을 기록해 두세요.

```bash
...
Outputs:
AxOnGeneralStack.UserInterfaceUserInterfaceDomanNameXXXXXXXX = dxxxxxxxxxxxxx.cloudfront.net
AxOnGeneralStack.AuthenticationUserPoolLinkXXXXX = https://xxxxx.console.aws.amazon.com/cognito/v2/idp/user-pools/xxxxx_XXXXX/users?region=xxxxx
AxOnGeneralStack.ApiKeysSecretNameXXXX = ApiKeysSecretName-xxxxxx
...
```

**8단계.** 위의 출력에서 생성된 **Cognito User Pool** 링크를 엽니다. 예: `https://xxxxx.console.aws.amazon.com/cognito/v2/idp/user-pools/xxxxx_XXXXX/users?region=xxxxx`

**9단계.** 웹 인터페이스 로그인에 사용할 사용자를 추가합니다.

**10단계.** 위의 출력에서 `User Interface` URL을 엽니다. 예: `dxxxxxxxxxxxxx.cloudfront.net`

**11단계.** **8단계**에서 생성한 사용자로 로그인하고 지시사항을 따릅니다.

**12단계.** (선택사항) 통합 테스트 실행
테스트는 Cognito 사용자를 생성하기 때문에 AWS 계정에 대한 인증이 필요합니다. 또한 테스트는 Bedrock에서 활성화해야 하는 `anthropic.claude-instant-v1` (Claude Instant), `anthropic.claude-3-haiku-20240307-v1:0` (Claude 3 Haiku) 및 `amazon.titan-embed-text-v1` (Titan Embeddings G1 - Text)를 사용합니다.

테스트를 실행하려면 (위 단계에서 사용한 URL로 교체):
```bash
REACT_APP_URL=https://dxxxxxxxxxxxxx.cloudfront.net pytest integtests/ --ignore integtests/user_interface -n 3 --dist=loadfile 
```

UI 테스트를 실행하려면 먼저 [geckodriver](https://github.com/mozilla/geckodriver)를 다운로드하고 실행해야 합니다:
```bash
REACT_APP_URL=https://dxxxxxxxxxxxxx.cloudfront.net pytest integtests/user_interface 
```

## 모니터링

배포가 완료되면 선택한 리전에서 리소스 사용을 모니터링하기 위한 [Amazon CloudWatch 대시보드](https://console.aws.amazon.com/cloudwatch)를 사용할 수 있습니다.

자세한 내용은 [모니터링 페이지](../documentation/monitoring.md)를 참조하세요.

## 사용자 인터페이스 로컬 실행

사용자 인터페이스를 변경하여 실험하려면 인터페이스를 로컬에서 실행할 수 있습니다. [`lib/user-interface/react-app`](https://github.com/shkim4u/ax-on-general-with-aws/blob/main/lib/user-interface/react-app/README.md) 폴더의 README 파일에서 지침을 참조하세요.

## 영어가 아닌 인덱스로 Kendra 사용

영어가 아닌 언어로 된 인덱스로 Kendra를 사용하는 경우, 코드 수정이 필요합니다.

`lib/shared/layers/python-sdk/python/genai_core/kendra/query.py` 파일의 필터를 수정해야 합니다.

프랑스어 예시:
```python
    if kendra_index_external or kendra_use_all_data:
        result = kendra.retrieve(
            IndexId=kendra_index_id,
            QueryText=query,
            PageSize=limit,
            PageNumber=1,
            AttributeFilter={'AndAllFilters': [{"EqualsTo": {"Key": "_language_code","Value": {"StringValue": "fr"}}}]}
        )
    else:
        result = kendra.retrieve(
            IndexId=kendra_index_id,
            QueryText=query,
            PageSize=limit,
            PageNumber=1,
            AttributeFilter={'AndAllFilters':
                [
                    {"EqualsTo": {"Key": "_language_code","Value": {"StringValue": "fr"}}},
                    {"EqualsTo": {"Key": "workspace_id","Value": {"StringValue": workspace_id}}}
                ]
            }
        )
```

**중요:** 이러한 변경을 한 후에는 솔루션을 재배포하는 것이 필요합닏다:

```bash
npx cdk deploy --require-approval never
```

## 정리

다음 명령어를 실행하여 스택과 AWS 계정에 생성된 모든 관련 리소스를 제거할 수 있습니다:

```bash
npx cdk destroy
```

> **참고**: 배포된 리소스에 따라 스택 삭제에 최대 45분까지 걸릴 수 있습니다. 삭제가 여러 번 실패하는 경우, 남아있는 스택의 ENI를 수동으로 삭제하세요. AWS 콘솔의 [여기](https://console.aws.amazon.com/ec2/home#NIC)에서 검색 창을 사용하여 VPC/서브넷 등으로 ENI를 필터링할 수 있습니다. 그런 다음 스택 삭제를 다시 시도하세요.
