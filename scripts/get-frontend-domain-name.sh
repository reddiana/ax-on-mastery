#!/bin/bash

# Get the user interface website domain name with CloudFormation name"AxOnMasteryStack".
aws cloudformation describe-stacks --stack-name AxOnMasteryStack --query "Stacks[0].Outputs[?starts_with(OutputKey, 'UserInterfacePublicWebsiteUserInterfaceDomainName')].OutputValue" --output text
