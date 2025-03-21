import os
import sys
here = os.path.dirname(__file__)
sys.path.append(here + "/../../src/lambda/python-sdk/python")
sys.path.append(here + "/../../src/lambda/model-interfaces/langchain/functions/request-handler")
sys.path.append(here + "/../../book/notebooks")

import dotenv
dotenv.load_dotenv()

import json
import boto3
import genai_core.utils.json
import genai_core.websites.crawler

PROCESSING_BUCKET_NAME = os.environ["INPUT_BUCKET_NAME"]
WORKSPACE_ID = os.environ["WORKSPACE_ID"]
# Set by AppSync resolver.
# DOCUMENT_ID = os.environ["DOCUMENT_ID"]
# OBJECT_KEY = os.environ["INPUT_OBJECT_KEY"]
s3_client = boto3.client("s3")

# def test_add_website(mocker):
#     mock = mocker.patch("genai_core.documents.create_document", return_value=document)
#     input = {
#         "sitemap": True,
#         "workspaceId": "id",
#         "address": "https://address.",
#         "followLinks": False,
#         "limit": 90000,
#         "contentTypes": [],
#     }
#     response = add_website(input)
#     mock.assert_called_once_with(
#         workspace_id=input.get("workspaceId"),
#         document_type="website",
#         document_sub_type="sitemap",
#         path=input.get("address"),
#         crawler_properties={
#             "follow_links": input.get("followLinks"),
#             "limit": 1000,
#             "content_types": input.get("contentTypes"),
#         },
#     )
#     assert response.get("documentId") == document.get("document_id")


def main():
    response = s3_client.get_object(Bucket=PROCESSING_BUCKET_NAME, Key=OBJECT_KEY)
    file_content = response["Body"].read().decode("utf-8")
    data = json.loads(file_content)
    print(data)

    workspace = data["workspace"]
    document = data["document"]
    priority_queue = data["priority_queue"]
    processed_urls = data["processed_urls"]
    follow_links = data["follow_links"]
    limit = data["limit"]
    content_types = data["content_types"]

    return genai_core.websites.crawler.crawl_urls(
        workspace=workspace,
        document=document,
        priority_queue=priority_queue,
        processed_urls=processed_urls,
        follow_links=follow_links,
        limit=limit,
        content_types=content_types,
    )


if __name__ == "__main__":
    main()
