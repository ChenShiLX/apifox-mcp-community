"""
BaseService — 所有域 Service 的基类
==================================

提供对 ApifoxClient 的统一调用封装，所有子类通过 self._call()
调用端点，自动获得 Result[T] 包装。

CRUD 模板:
    对于遵循标准 {verb}_{domain} 命名约定的端点，可使用
    _list / _get / _create / _update / _delete 快捷方法。
    不遵循标准命名的域（如 project）应直接使用 _call()。

AI 分支透明查询:
    _list() 在 AI 分支模式下自动执行双路查询——先查源分支（main 或
    APIFOX_BRANCH_ID 指定的分支），再查 AI 分支，合并后返回。
    _get() 先查 AI 分支，404 时自动 fallback 到源分支。

设计原则:
    - 不向 tools 层抛异常，所有错误通过 Result.fail() 传递
    - 不直接操作 HTTP，一切通过 ApifoxClient
    - 参数校验在 tools 层完成，Service 层只做组装和调用
"""

import logging
from typing import Any
from ..domain import Result

logger = logging.getLogger("ApifoxMCP.BaseService")


class BaseService:
    """所有域 Service 的基类。

    持有 ApifoxClient 引用，提供 _call() 便捷方法。
    子类通过 super().__init__(client) 初始化。
    """

    # 树形结构的 list 端点——合并逻辑不适用，直接返回分支结果
    _TREE_LIST_ENDPOINTS = {
        "list_api_folders",
        "list_schema_folders",
        "list_response_folders",
        "list_test_case_categories",
        "list_test_scenario_tree",
    }

    def __init__(self, client: Any) -> None:
        self._client = client

    # ------------------------------------------------------------------
    # 通用调用
    # ------------------------------------------------------------------

    def _call(
        self,
        endpoint_key: str,
        path_params: dict[str, Any] | None = None,
        query_params: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
        override_branch_id: str | None = None,
    ) -> Result[dict[str, Any]]:
        """调用指定端点并返回 Result。

        Args:
            endpoint_key: 端点注册表中的键名
            path_params: 路径参数
            query_params: 查询参数
            body: 请求体
            override_branch_id: X-Branch-Id 覆盖。None=默认, ""=main, "123"=分支123。

        Returns:
            Result.ok(data) 或 Result.fail(error, status_code)
        """
        return self._client.call_endpoint(
            endpoint_key,
            path_params=path_params,
            query_params=query_params,
            body=body,
            override_branch_id=override_branch_id,
        )

    # ------------------------------------------------------------------
    # AI 分支双路查询辅助
    # ------------------------------------------------------------------

    def _is_ai_branch_mode(self) -> bool:
        """当前是否处于 AI 分支模式。"""
        return getattr(self._client, "is_ai_branch_mode", False)

    def _source_branch_id(self) -> str:
        """AI 分支模式下源分支的 X-Branch-Id 值。

        委托给 ApifoxClient.source_branch_id（公开属性）。
        """
        return getattr(self._client, "source_branch_id", "")

    @staticmethod
    def _merge_by_id(source_data: Any, branch_data: Any) -> Any:
        """按 id 合并两个列表，分支数据覆盖源分支同名 ID。"""
        if not isinstance(source_data, list) or not isinstance(branch_data, list):
            return branch_data if branch_data is not None else source_data

        merged: dict[int, Any] = {}
        for item in source_data:
            if isinstance(item, dict) and "id" in item:
                merged[item["id"]] = item
        for item in branch_data:
            if isinstance(item, dict) and "id" in item:
                merged[item["id"]] = item
        return list(merged.values())

    # ------------------------------------------------------------------
    # CRUD 模板
    # ------------------------------------------------------------------

    def _list(
        self,
        domain: str,
        endpoint_key: str | None = None,
        path_params: dict[str, Any] | None = None,
        **query_params: Any,
    ) -> Result[dict[str, Any]]:
        """列表查询模板。

        默认使用 list_{domain}s 端点键名。
        AI 分支模式下自动双路查询：源分支 + AI 分支，合并结果。

        Args:
            domain: 域名（如 "environment"）
            endpoint_key: 端点键名覆盖
            path_params: 路径参数（某些 list 端点需要 project_id 等）
            **query_params: 额外查询参数
        """
        key = endpoint_key or f"list_{domain}s"

        # 非 AI 分支模式：直接查询
        if not self._is_ai_branch_mode():
            return self._call(key, path_params=path_params, query_params=query_params or None)

        # 树形端点不合并
        if key in self._TREE_LIST_ENDPOINTS:
            return self._call(key, path_params=path_params, query_params=query_params or None)

        # AI 分支模式：双路查询 + 合并
        qp = query_params or None
        source_id = self._source_branch_id()
        source_label = source_id or "main"

        source_result = self._call(key, path_params=path_params, query_params=qp, override_branch_id=source_id)
        branch_result = self._call(key, path_params=path_params, query_params=qp)

        if source_result.success and branch_result.success:
            merged = self._merge_by_id(source_result.data, branch_result.data)
            logger.info(
                "_list(%s): src(%s)=%s branch=%s merged=%s",
                key, source_label,
                len(source_result.data) if isinstance(source_result.data, list) else "?",
                len(branch_result.data) if isinstance(branch_result.data, list) else "?",
                len(merged) if isinstance(merged, list) else "?",
            )
            return Result.ok(merged)

        if source_result.success:
            logger.warning("_list(%s): branch failed, fallback to source(%s): %s",
                           key, source_label, branch_result.error)
            return source_result

        if branch_result.success:
            logger.warning("_list(%s): source(%s) failed, fallback to branch: %s",
                           key, source_label, source_result.error)
            return branch_result

        return Result.fail(
            f"双路查询均失败: source({source_label})={source_result.error}, "
            f"branch={branch_result.error}"
        )

    def _get(
        self,
        domain: str,
        id_param: str,
        id_value: Any,
        endpoint_key: str | None = None,
        extra_path_params: dict[str, Any] | None = None,
        **query_params: Any,
    ) -> Result[dict[str, Any]]:
        """详情查询模板。

        AI 分支模式下先查分支，404 时自动 fallback 到源分支。

        Args:
            domain: 域名
            id_param: 路径参数名（如 "environment_id"）
            id_value: 路径参数值
            endpoint_key: 端点键名覆盖
            extra_path_params: 额外路径参数（如 project_id）
            **query_params: 额外查询参数
        """
        key = endpoint_key or f"get_{domain}"
        path_params = {id_param: id_value}
        if extra_path_params:
            path_params.update(extra_path_params)
        qp = query_params or None

        if not self._is_ai_branch_mode():
            return self._call(key, path_params=path_params, query_params=qp)

        # 分支优先
        result = self._call(key, path_params=path_params, query_params=qp)
        if result.success:
            return result

        # 404 → fallback 到源分支
        if result.status_code == 404 or "不存在" in str(result.error or ""):
            source_id = self._source_branch_id()
            logger.info("_get(%s/%s): not in branch, trying source(%s)",
                        key, id_value, source_id or "main")

            # 主路径：使用源分支 ID（如果有）fallback
            fallback_result = self._call(
                key, path_params=path_params, query_params=qp,
                override_branch_id=source_id,
            )
            if fallback_result.success:
                return fallback_result

            # 如果源分支 fallback 也 404 且 source_id 非空，
            # 尝试完全不带 X-Branch-Id header（服务端默认 main）。
            # 部分端点（如 websocket）在显式指定分支 ID 时行为
            # 可能与无 header 查询不同。
            if source_id and (fallback_result.status_code == 404 or
                              "不存在" in str(fallback_result.error or "")):
                logger.info("_get(%s/%s): source(%s) also 404, trying no branch header",
                            key, id_value, source_id)
                return self._call(
                    key, path_params=path_params, query_params=qp,
                    override_branch_id="",
                )

            return fallback_result

        return result

    def _create(
        self,
        domain: str,
        body: dict[str, Any],
        endpoint_key: str | None = None,
    ) -> Result[dict[str, Any]]:
        """创建模板。

        默认使用 create_{domain} 端点键名。

        Args:
            domain: 域名
            body: 请求体（创建数据）
            endpoint_key: 端点键名覆盖
        """
        key = endpoint_key or f"create_{domain}"
        return self._call(key, body=body)

    def _update(
        self,
        domain: str,
        id_param: str,
        id_value: Any,
        body: dict[str, Any],
        endpoint_key: str | None = None,
    ) -> Result[dict[str, Any]]:
        """更新模板。

        默认使用 update_{domain} 端点键名。

        Args:
            domain: 域名
            id_param: 路径参数名
            id_value: 路径参数值
            body: 请求体（更新数据）
            endpoint_key: 端点键名覆盖
        """
        key = endpoint_key or f"update_{domain}"
        return self._call(key, path_params={id_param: id_value}, body=body)

    def _delete(
        self,
        domain: str,
        id_param: str,
        id_value: Any,
        endpoint_key: str | None = None,
    ) -> Result[dict[str, Any]]:
        """删除模板。

        默认使用 delete_{domain} 端点键名。

        Args:
            domain: 域名
            id_param: 路径参数名
            id_value: 路径参数值
            endpoint_key: 端点键名覆盖
        """
        key = endpoint_key or f"delete_{domain}"
        return self._call(key, path_params={id_param: id_value})
