#!/bin/bash
set -e

# Set the first argument as flag to build the UI.
BUILD_UI=$1

# Execute npm build inside the directory of "lib/user-interface/react-app".
cd lib/user-interface/react-app || exit

# If BUILD_UI is true, then build the UI.
if [ "$BUILD_UI" == "true" ]; then
  npm ci
  npm run build
else
  echo "BUILD_UI is not set. Skipping UI rebuild but checking the existence of dist directory..."
#  # If dist directory does not exist, then exit.
#  if [ ! -d "dist" ]; then
#    echo "Set with BUILD_UI false but dist directory does not exist. Exiting..."
#    exit 1
#  else
#    echo "dist directory exists. Skipping UI rebuild..."
#  fi
  # If dist directory exists, then delete it.
  if [ -d "dist" ]; then
    echo "dist directory exists. Deleting dist directory..."
    rm -rf dist
  fi
fi

# Get S3 bucket name with name starting with "axongeneralstack-userinterfacewebsitebucket" and tag "aws:cloudformation:stack-name=AxOnGeneralStack".
export UI_BUCKET_NAME=$(aws s3api list-buckets --query "Buckets[?starts_with(Name, 'axongeneralstack-userinterfacewebsitebucket')].Name | [0]" --output text) || exit
echo "Using UI_BUCKET_NAME: $UI_BUCKET_NAME"

# If UI_BUCKET_NAME is empty or None, then exit.
if [ -z "$UI_BUCKET_NAME" ] || [ "$UI_BUCKET_NAME" == "None" ]; then
  echo "UI_BUCKET_NAME is empty or None. Exiting..."
  exit 1
fi

# Copy the build dist files to the S3 bucket.
aws s3 cp dist s3://"${UI_BUCKET_NAME}"/ --recursive --include "*"

# Return to the previous directory.
cd - || exit
