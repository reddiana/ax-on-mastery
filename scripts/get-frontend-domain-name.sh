#!/bin/bash

# Get the user interface website domain name with CloudFormation name"AxOnGeneralStack".
aws cloudformation describe-stacks --stack-name AxOnGeneralStack --query "Stacks[0].Outputs[?starts_with(OutputKey, 'UserInterfacePublicWebsiteUserInterfaceDomainName')].OutputValue" --output text
