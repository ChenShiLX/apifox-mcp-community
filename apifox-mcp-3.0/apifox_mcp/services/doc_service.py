"""
DocService — 文档管理服务
=========================

Layer 2 域，管理项目的在线文档。
包含完整的 CRUD: list/get/create/update/delete docs。
"""

from typing import Any
from .base_service import BaseService
from ..domain import Result


class DocService(BaseService):
    """文档管理服务。

    管理项目的在线文档（API 文档的补充说明）。
    Layer 2 动态注册。
    """

    def list_docs(self) -> Result[dict[str, Any]]:
        """获取项目文档列表。

        对应端点: list_docs (GET /api/v1/docs)

        Returns:
            Result.ok(data) — data 包含文档列表
        """
        return self._list("doc")

    def get_doc(self, doc_id: int) -> Result[dict[str, Any]]:
        """获取指定文档详情。

        对应端点: get_doc_detail (GET /api/v1/docs/{docId})

        Args:
            doc_id: 文档 ID

        Returns:
            Result.ok(data) — data 包含文档内容和元数据
        """
        return self._get("doc", "docId", doc_id, endpoint_key="get_doc_detail")

    def create_doc(self, body: dict[str, Any]) -> Result[dict[str, Any]]:
        """创建文档。

        对应端点: create_doc (POST /api/v1/doc)

        Args:
            body: 文档数据（名称、内容、目录等）

        Returns:
            Result.ok(data) — data 包含创建的文档信息
        """
        return self._call("create_doc", body=body)

    def update_doc(
        self, doc_id: int, body: dict[str, Any]
    ) -> Result[dict[str, Any]]:
        """修改指定文档。

        对应端点: update_doc (PUT /api/v1/doc/{doc_id})

        Args:
            doc_id: 文档 ID
            body: 更新数据

        Returns:
            Result.ok(data) — data 包含更新后的文档信息
        """
        return self._call(
            "update_doc",
            path_params={"doc_id": doc_id},
            body=body,
        )

    def delete_doc(self, doc_id: int) -> Result[dict[str, Any]]:
        """删除指定文档。

        对应端点: delete_doc (DELETE /api/v1/doc/{doc_id})

        Args:
            doc_id: 文档 ID

        Returns:
            Result.ok(data) 或 Result.fail(error)
        """
        return self._call(
            "delete_doc",
            path_params={"doc_id": doc_id},
        )
