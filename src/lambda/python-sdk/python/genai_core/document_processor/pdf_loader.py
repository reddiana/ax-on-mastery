from typing import List
import boto3
import pdfplumber
from langchain.docstore.document import Document

class CustomPDFLoader:
    """PDF 파일을 처리하기 위한 커스텀 로더 클래스"""
    
    def __init__(self, bucket_name: str, object_key: str):
        """
        Args:
            bucket_name (str): S3 버킷 이름
            object_key (str): S3 객체 키
        """
        self.bucket_name = bucket_name
        self.object_key = object_key
        self.s3_client = boto3.client("s3")

    def load(self) -> List[Document]:
        """
        S3에서 PDF 파일을 다운로드하고 pdfplumber를 사용하여 텍스트를 추출합니다.
        각 페이지를 개별 Document 객체로 반환합니다.
        
        Returns:
            List[Document]: 각 페이지의 텍스트를 포함하는 Document 객체 리스트
        """
        # S3에서 PDF 파일 다운로드
        response = self.s3_client.get_object(
            Bucket=self.bucket_name,
            Key=self.object_key
        )
        
        # 임시 파일로 PDF 저장
        with open("/tmp/temp.pdf", "wb") as f:
            f.write(response["Body"].read())
        
        # pdfplumber로 PDF 처리
        documents = []
        with pdfplumber.open("/tmp/temp.pdf") as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                text_content = page.extract_text() or ""
                documents.append(Document(
                    page_content=text_content,
                    metadata={
                        "source": f"s3://{self.bucket_name}/{self.object_key}",
                        "file_type": "pdf",
                        "page": page_num,
                        "total_pages": len(pdf.pages)
                    }
                ))
        
        return documents 