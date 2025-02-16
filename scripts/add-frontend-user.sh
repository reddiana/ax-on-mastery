#!/bin/bash

set -e

# Set user email from the first argument.
USER_EMAIL=$1

# If the user email is empty, then exit.
if [ -z "$USER_EMAIL" ]; then
  # Display the usage message.
  echo "User email is empty."
  echo "Usage: $0 <user-email>"
  echo "Ex) $0 user@example.com"
  echo "Exiting..."
  exit 1
fi

# Get Amazon Cognito user pool ID with CloudFormation name "GenAIChatBotStack".
USER_POOL_ID=$(aws cloudformation describe-stacks --stack-name GenAIChatBotStack --query "Stacks[0].Outputs[?starts_with(OutputKey, 'AuthenticationUserPoolId')].OutputValue" --output text) || exit
echo "User Pool ID: $USER_POOL_ID"

# Add a user to the Amazon Cognito user pool.
# (Note) Modify the email address as needed.
aws cognito-idp admin-create-user --user-pool-id "${USER_POOL_ID}" --username "${USER_EMAIL}" --user-attributes Name=email,Value="${USER_EMAIL}" --desired-delivery-mediums EMAIL
