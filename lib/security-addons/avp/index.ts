import * as cdk from "aws-cdk-lib";
import { Construct } from 'constructs';
import * as verifiedpermissions from "@cdklabs/cdk-verified-permissions";

export interface VerifiedPermissionsProps extends cdk.StackProps {
  readonly config: any;
}

export class VerifiedPermissionsStack extends Construct {
  public readonly policyStore: verifiedpermissions.PolicyStore;
  public readonly policyStoreId: string;
  public readonly policyStoreArn: string;

  constructor(scope: Construct, id: string, props: VerifiedPermissionsProps) {
    super(scope, id);

    // Define the schema.
    const schema = {
      OpenDARTAgent: {
        entityTypes: {
          Corporate: {
            shape: {
              type: "Record",
              attributes: {}
            },
            memberOfTypes: []
          },
          Role: {
            shape: {
              type: "Record",
              attributes: {}
            },
            memberOfTypes: []
          },
          User: {
            shape: {
              type: "Record",
              attributes: {}
            },
            memberOfTypes: ["Role"]
          }
        },
        actions: {
          ReadCorporateData: {
            appliesTo: {
              context: {
                type: "Record",
                attributes: {}
              },
              resourceTypes: ["Corporate"],
              principalTypes: ["User"]
            }
          }
        }
      }
    };

    // Create Policy Store
    this.policyStore = new verifiedpermissions.PolicyStore(
      this,
      "PolicyStore", {
      schema: schema,
      validationSettings: {
        mode: verifiedpermissions.ValidationSettingsMode.STRICT,
      },
      description: "Policy store for additional authorization controls over LLM applications.",
    });
  }
}
