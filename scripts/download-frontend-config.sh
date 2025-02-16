#!/bin/bash

set -e

# Get the user interface website domain name with CloudFormation name"GenAIChatBotStack".
WEBSITE_URL=$(aws cloudformation describe-stacks --stack-name GenAIChatBotStack --query "Stacks[0].Outputs[?starts_with(OutputKey, 'UserInterfacePublicWebsiteUserInterfaceDomainName')].OutputValue" --output text) || exit
echo "Website URL: $WEBSITE_URL"

# Download the file and save it to the specified directory, overwriting if it exists.
curl -o lib/user-interface/react-app/public/aws-exports.json "${WEBSITE_URL}"/aws-exports.json

