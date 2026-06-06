"""
ImportExportService — 导入导出服务
===================================

Layer 2+3 域，管理 OpenAPI/Swagger 格式的导入导出。
包含 2 个端点: import + export。
"""

from typing import Any
from .base_service import BaseService
from ..domain import Result, ExportFormat, OASVersion, ExportScopeType, ImportOverwriteBehavior

# 将 MCP 工具的 ImportOverwriteBehavior 映射到 Apifox API 的 apiOverwriteMode
_API_OVERWRITE_MODE_MAP: dict[ImportOverwriteBehavior, str] = {
    "OVERWRITE_EXISTING": "methodAndPath",
    "AUTO_MERGE": "merge",
    "KEEP_EXISTING": "ignore",
    "CREATE_NEW": "both",
}

# 将 MCP 工具的 export_format 映射到 Apifox API 的 format 值
_EXPORT_FORMAT_MAP: dict[ExportFormat, str] = {
    "JSON": "json",
    "YAML": "yaml",
}

# 将 MCP 工具的 OAS version 映射到 Apifox API 的 version 值
_OAS_VERSION_MAP: dict[OASVersion, str] = {
    "3.1": "openapi31",
    "3.0": "openapi30",
    "2.0": "openapi2",
}

# 将 MCP 工具的 api_scope 映射到 Apifox API 的 type 整数 + 对应的 ID 字段名
_SCOPE_MAP: dict[ExportScopeType, tuple[int, str]] = {
    "ALL":                (1, ""),                  # type=1: 全部，无需 ID 字段
    "SELECTED_ENDPOINTS": (2, "apiDetailId"),       # type=2: 按接口 ID 筛选
    "SELECTED_TAGS":      (3, "includeTags"),       # type=3: 按标签筛选
    "SELECTED_FOLDERS":   (4, "selectedFolderIds"), # type=4: 按目录筛选
}


def _parse_id(raw: str) -> int | str:
    """将逗号分隔列表中的单个 ID 字符串转为整数，失败则保留原始字符串（用于标签名）。"""
    stripped = raw.strip()
    try:
        return int(stripped)
    except ValueError:
        return stripped


class ImportExportService(BaseService):
    """导入导出服务。

    管理 OpenAPI/Swagger 格式数据的导入导出。
    可在 Layer 1（核心工具）和 Layer 3 中双重注册。
    """

    def import_openapi(
        self,
        project_id: int,
        file_data: str,
        format: str = "openapi",
        overwrite_behavior: ImportOverwriteBehavior = "KEEP_EXISTING",
    ) -> Result[dict[str, Any]]:
        """导入 OpenAPI/Swagger 格式数据。

        对应端点: import_openapi
            (POST /api/v1/projects/{projectId}/import-data)

        Args:
            project_id: 项目 ID
            file_data: 文件内容（JSON/YAML 字符串）
            format: 数据格式 (openapi / swagger)
            overwrite_behavior: 覆盖策略
                (OVERWRITE_EXISTING / AUTO_MERGE / KEEP_EXISTING / CREATE_NEW)

        Returns:
            Result.ok(data) — data 包含导入结果
        """
        return self._call(
            "import_openapi",
            path_params={"projectId": project_id},
            body={
                "data": file_data,
                "importFormat": format,
                "apiOverwriteMode": _API_OVERWRITE_MODE_MAP.get(
                    overwrite_behavior, "ignore"
                ),
            },
        )

    def export_openapi(
        self,
        project_id: int,
        export_format: ExportFormat = "JSON",
        version: OASVersion = "3.1",
        api_scope: ExportScopeType = "ALL",
        api_scope_ids: str | None = None,
        exclude_fields: str | None = None,
    ) -> Result[dict[str, Any]]:
        """导出 OpenAPI 格式数据。

        对应端点: export_openapi
            (POST /api/v1/projects/{projectId}/export-openapi)

        Args:
            project_id: 项目 ID
            export_format: 导出格式 (JSON / YAML)
            version: OpenAPI 版本 (3.1 / 3.0 / 2.0)
            api_scope: 导出范围 (ALL / SELECTED_TAGS / SELECTED_ENDPOINTS /
                       SELECTED_FOLDERS)
            api_scope_ids: 范围 IDs（scope 非 ALL 时必传）
            exclude_fields: 排除字段

        Returns:
            Result.ok(data) — data 包含 OpenAPI 文档内容
        """
        scope_type, scope_id_field = _SCOPE_MAP[api_scope]
        body: dict[str, Any] = {
            "format": _EXPORT_FORMAT_MAP[export_format],
            "version": _OAS_VERSION_MAP[version],
            "type": scope_type,
        }
        if api_scope_ids is not None and scope_id_field:
            # 解析逗号分隔的 ID 字符串为列表
            # SELECTED_TAGS 的 ID 是标签名字符串，其他是整数 ID
            ids = [_parse_id(x) for x in api_scope_ids.split(",") if x.strip()]
            body[scope_id_field] = ids
        if exclude_fields is not None:
            body["excludeFields"] = exclude_fields
        return self._call(
            "export_openapi",
            path_params={"projectId": project_id},
            body=body,
        )
