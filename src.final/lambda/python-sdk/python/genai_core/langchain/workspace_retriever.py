from aws_lambda_powertools import Logger
import genai_core.semantic_search
from genai_core.langchain.query_transformation import QueryExpander
from typing import List, Optional
from langchain.callbacks.manager import CallbackManagerForRetrieverRun
from langchain_core.callbacks.base import BaseCallbackHandler
from langchain.schema import BaseRetriever, Document

logger = Logger(__name__)

def flatten_and_dedup_docs(documents: list[list], callback_handler: Optional[BaseCallbackHandler] = None):
    # 중첩 리스트를 평탄화
    flattened_docs = [doc for sublist in documents for doc in sublist]
    print(f"\nFLATTENED DOCS: {len(flattened_docs)}")

    # 상태 메시지: 평탄화 완료
    if callback_handler and hasattr(callback_handler, 'send_status_message'):
        callback_handler.send_status_message(
            f"📋 총 {len(flattened_docs)}개의 문서를 평탄화했습니다.",
            append_new_line=True
        )

    # chunk_id를 키로 사용하여 딕셔너리 생성 (자동으로 중복 제거)
    deduped_dict = {
        doc.metadata.get('chunk_id'): doc
        for doc in flattened_docs
        if doc.metadata.get('chunk_id')
    }
    print(f"\nDEDUPED DOCS: {len(deduped_dict.values())}")

    # 상태 메시지: 중복 제거 완료
    if callback_handler and hasattr(callback_handler, 'send_status_message'):
        callback_handler.send_status_message(
            f"🔧 중복 제거 후 {len(deduped_dict.values())}개의 고유 문서가 남았습니다.",
            append_new_line=True
        )

    # 딕셔너리의 값들을 리스트로 변환
    return list(deduped_dict.values())


class WorkspaceRetriever(BaseRetriever):
    workspace_id: str
    documents_found: List[Document] = []
    context_document_limit: int = 3
    use_semantic_search: bool = True
    callback_handler: Optional[BaseCallbackHandler] = None

    def _send_status_message(self, message: str, append_new_line: bool = False):
        """상태 메시지를 클라이언트로 전송"""
        if self.callback_handler and hasattr(self.callback_handler, 'send_status_message'):
            self.callback_handler.send_status_message(message, append_new_line=append_new_line)

    def get_last_search_documents(self) -> List[Document]:
        return self.documents_found

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> List[Document]:
        logger.debug("SearchRequest", query=query)
        # 검색 시작 알림
        # query를 메시지에 포함하고 100자로 제한
        truncated_query = query[:100] if len(query) > 100 else query
        self._send_status_message(f"🔍 사용자 입력 [{truncated_query}] 관련 문서를 검색하고 있습니다...", append_new_line=True)
        try:
            result = genai_core.semantic_search.semantic_search(
                self.workspace_id, query, limit=self.context_document_limit, full_response=False, use_semantic_search=self.use_semantic_search
            )

            self.documents_found = [
                self._get_document(item) for item in result.get("items", [])
            ]

            # 검색 완료 알림
            self._send_status_message(f"✅ 사용자 입력 [{truncated_query}]에 대해 {len(self.documents_found)}개의 관련 문서를 찾았습니다.", append_new_line=True)

            return self.documents_found
        except Exception as e:
            logger.error(f"Document search error: {str(e)}", exc_info=True)
            # 검색 실패 알림
            self._send_status_message(f"❌ 사용자 입력 [{truncated_query}] 관련 문서 검색 중 오류가 발생했습니다.", append_new_line=True)
            raise e

    def _get_document(self, item):
        content = item["content"]
        content_complement = item.get("content_complement")

        page_content = content
        if content_complement:
            # (2025-10-03) KSH:
            # - Workspace에서 "extract_metadata" 옵션이 있을 경우 "content_complement"는 메타데이터를 저장하므로 page_content = content로 설정
            # - 그렇지 않으면 필요에 의해 주입된 것이므로 page_content = content_complement로 설정
            import genai_core.workspaces
            workspace = genai_core.workspaces.get_workspace(self.workspace_id)
            page_content = content if workspace.get("extract_metadata", False) else content_complement

        metadata = {
            "chunk_id": item["chunk_id"],
            "workspace_id": item["workspace_id"],
            "document_id": item["document_id"],
            "document_sub_id": item["document_sub_id"],
            "document_type": item["document_type"],
            "document_sub_type": item["document_sub_type"],
            "content_complement": item.get("content_complement", ""),
            "path": item["path"],
            "title": item["title"],
            "score": item["score"]
        }

        return Document(page_content=page_content, metadata=metadata)

class SearchResultCollector:
    def __init__(self, retriever):
        self.retriever = retriever
        self.all_documents = []

    def collect_documents(self, query_results):
        """검색 결과를 수집하고 저장"""
        if isinstance(query_results, list):
            self.all_documents.extend(query_results)
        else:
            self.all_documents.append(query_results)
        return query_results

    def get_all_documents(self):
        """수집된 모든 문서 반환"""
        # return list(set(self.all_documents))  # 중복 제거
        return self.all_documents

"""
쿼리 확장 기능을 독자적으로 수행하는 WorkspaceRetriever.
현재는 사용되지 않습니다.
"""
class QueryExpandedWorkspaceRetriever(WorkspaceRetriever):
    # 부모 클래스(WorkspaceRetriever)의 필드들 => Be pydantic!!!
    workspace_id: str
    documents_found: List[Document] = []
    search_limit: int = 3

    # 자식 클래스의 새로운 필드들
    query_expander: QueryExpander
    num_expansions: int = 3
    last_expanded_queries: List[str] = []

    def __init__(self, workspace_id: str, query_expander: QueryExpander, num_expansions: int = 3):
        # super().__init__(workspace_id=workspace_id)
        # self.query_expander = query_expander
        # self.num_expansions = num_expansions
        # self.last_expanded_queries = []
        # Pydantic 모델 초기화를 위한 딕셔너리 생성
        init_data = {
            "workspace_id": workspace_id,
            "query_expander": query_expander,
            "num_expansions": num_expansions,
            "documents_found": [],
            "last_expanded_queries": []
        }
        super().__init__(**init_data)

    def _get_relevant_documents(
            self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> List[Document]:
        # 원본 쿼리를 확장
        expanded_queries = self.query_expander.run(query, number=self.num_expansions)
        self.last_expanded_queries = expanded_queries

        logger.debug("Expanded queries",
                     original_query=query,
                     expanded_queries=expanded_queries)

        # 각 확장된 쿼리에 대해 검색 수행
        all_documents = []
        for expanded_query in expanded_queries:
            result = genai_core.semantic_search.semantic_search(
                self.workspace_id,
                expanded_query,
                limit=self.search_limit,
                full_response=False
            )

            documents = [self._get_document(item) for item in result.get("items", [])]
            all_documents.append(documents)

        # 결과 문서들을 중복 제거하여 병합
        flattened_docs = [doc for sublist in all_documents for doc in sublist]
        unique_docs = []
        seen_chunk_ids = set()

        for doc in flattened_docs:
            chunk_id = doc.metadata["chunk_id"]
            if chunk_id not in seen_chunk_ids:
                seen_chunk_ids.add(chunk_id)
                unique_docs.append(doc)

        self.documents_found = unique_docs
        return self.documents_found

    def get_last_expanded_queries(self) -> List[str]:
        """마지막으로 확장된 쿼리들을 반환합니다."""
        return self.last_expanded_queries
