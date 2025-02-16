#!/bin/bash

# Get the user interface website domain name with CloudFormation name"GenAIChatBotStack".
aws cloudformation describe-stacks --stack-name GenAIChatBotStack --query "Stacks[0].Outputs[?starts_with(OutputKey, 'UserInterfacePublicWebsiteUserInterfaceDomainName')].OutputValue" --output text
