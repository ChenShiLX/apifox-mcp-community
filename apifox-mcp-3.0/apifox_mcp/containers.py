"""
依赖注入容器
===========

集中管理所有依赖，通过工厂方法创建完整服务容器。
参考 v2 containers.py 模式，适配 v3 四层架构。

初始化链:
    HttpClient → ApifoxClient → 13 Services → ServiceContainer
"""

import logging
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from .domain.constants import (
    APIFOX_PUBLIC_API_BASE,
    APIFOX_BRANCH_ID,
    APIFOX_AI_BRANCH,
)
from .repository import HttpClient, ApifoxClient
from .services import (
    ProjectService,
    HttpApiService,
    SchemaService,
    ResponseService,
    EnvironmentService,
    GlobalParamService,
    TestCaseService,
    TestScenarioService,
    TestReportService,
    ImportExportService,
    DocService,
    CustomEndpointService,
    WebSocketService,
    BranchService,
)
from .services.orchestration import ScaffoldService, ProjectAnalysisService

logger = logging.getLogger("ApifoxMCP.Containers")


@dataclass
class ServiceContainer:
    """服务容器，持有所有依赖的引用。

    通过 create() 工厂方法构建，确保正确的初始化顺序。
    Tools 层通过容器获取所需的 Service 实例。

    使用示例:
        >>> container = ServiceContainer.create(
        ...     token="xxx",
        ...     project_id="12345",
        ... )
        >>> result = container.environment_service.list_environments()
    """

    # 基础设施
    http_client: HttpClient
    apifox_client: ApifoxClient

    # Layer 1 服务
    project_service: ProjectService

    # Layer 2 服务（13 个域）
    http_api_service: HttpApiService
    schema_service: SchemaService
    response_service: ResponseService
    environment_service: EnvironmentService
    global_param_service: GlobalParamService
    test_case_service: TestCaseService
    test_scenario_service: TestScenarioService
    test_report_service: TestReportService
    import_export_service: ImportExportService
    doc_service: DocService
    custom_endpoint_service: CustomEndpointService
    websocket_service: WebSocketService

    # AI 分支服务（可选，仅 AI 分支模式激活）
    branch_service: BranchService | None = None

    # Layer 3: 编排服务（跨域组合）
    scaffold_service: ScaffoldService | None = None
    project_analysis_service: ProjectAnalysisService | None = None

    @property
    def project_id(self) -> int:
        """预配置项目 ID（委托给 ApifoxClient，方便 Tools 层访问）。"""
        return self.apifox_client.project_id

    @staticmethod
    def create(
        token: str,
        project_id: str,
        base_url: str = APIFOX_PUBLIC_API_BASE,
    ) -> "ServiceContainer":
        """创建完整初始化的服务容器。

        按依赖顺序构建:
            1. HttpClient（HTTP 通信基础）
            2. [可选] BranchService（AI 分支模式下，在 ApifoxClient 之前初始化）
            3. ApifoxClient（Apifox API 封装）
            4. 各域 Service（业务逻辑）

        HTTP 超时与重试可通过环境变量覆盖:
            APIFOX_HTTP_TIMEOUT  — HTTP 超时秒数（默认 30.0）
            APIFOX_MAX_RETRIES   — 最大重试次数（默认 2）

        Args:
            token: Apifox API Token
            project_id: 预配置的项目 ID
            base_url: Apifox API 基础 URL（默认 https://api.apifox.com）

        Returns:
            完整初始化的 ServiceContainer 实例
        """
        # 基础设施层 — 支持环境变量覆盖超时/重试
        http_timeout = float(os.getenv("APIFOX_HTTP_TIMEOUT", "30.0"))
        http_max_retries = int(os.getenv("APIFOX_MAX_RETRIES", "2"))
        http_client = HttpClient(
            base_url=base_url,
            token=token,
            project_id=project_id,
            timeout=http_timeout,
            max_retries=http_max_retries,
        )

        # ── AI 分支初始化 ──
        branch_service: BranchService | None = None
        ai_branch_enabled = bool(APIFOX_AI_BRANCH)

        if ai_branch_enabled:
            # AI 分支模式：APIFOX_BRANCH_ID 指定来源分支（默认 main）。
            # 分支名 = {prefix}_{date}_from_{source}，避免同名冲突。
            source_id = None
            if APIFOX_BRANCH_ID:
                try:
                    source_id = int(APIFOX_BRANCH_ID)
                except ValueError:
                    logger.warning(
                        "APIFOX_BRANCH_ID=%s 无法解析为整数，将使用 main",
                        APIFOX_BRANCH_ID,
                    )
            source_label = str(source_id) if source_id else "main"
            today = datetime.now(timezone.utc).strftime("%Y%m%d")
            branch_name = f"{APIFOX_AI_BRANCH}_{today}_from_{source_label}"
            logger.info(
                "AI 分支模式启用: name=%s", branch_name,
            )
            http_client.set_automation_mode(True)
            branch_service = BranchService(http_client, int(project_id))
            branch_id = branch_service.ensure_ai_branch(
                branch_name,
                source_branch_id=source_id,
            )
            http_client.set_branch_id(str(branch_id))
            logger.info(
                "AI 分支就绪: id=%d, name=%s", branch_id, branch_name,
            )
        elif APIFOX_BRANCH_ID:
            http_client.set_branch_id(APIFOX_BRANCH_ID)
            logger.info("手动分支模式: branch_id=%s", APIFOX_BRANCH_ID)

        # Apifox 客户端
        apifox_client = ApifoxClient(http_client=http_client, project_id=project_id)
        if branch_service is not None:
            apifox_client.set_branch_service(branch_service)

        # 业务服务层（Layer 2: 域服务，每个仅依赖 ApifoxClient）
        http_api_svc = HttpApiService(apifox_client)
        schema_svc = SchemaService(apifox_client)
        response_svc = ResponseService(apifox_client)
        test_case_svc = TestCaseService(apifox_client)

        # 编排服务层（Layer 3: 跨域组合，依赖域服务）
        scaffold_svc = ScaffoldService(
            schema_service=schema_svc,
            http_api_service=http_api_svc,
            response_service=response_svc,
            project_id=int(project_id),
        )
        analysis_svc = ProjectAnalysisService(
            project_id=int(project_id),
            http_api_service=http_api_svc,
            schema_service=schema_svc,
            response_service=response_svc,
            test_case_service=test_case_svc,
        )

        return ServiceContainer(
            http_client=http_client,
            apifox_client=apifox_client,
            project_service=ProjectService(apifox_client),
            http_api_service=http_api_svc,
            schema_service=schema_svc,
            response_service=response_svc,
            environment_service=EnvironmentService(apifox_client),
            global_param_service=GlobalParamService(apifox_client),
            test_case_service=test_case_svc,
            test_scenario_service=TestScenarioService(apifox_client),
            test_report_service=TestReportService(apifox_client),
            import_export_service=ImportExportService(apifox_client),
            doc_service=DocService(apifox_client),
            custom_endpoint_service=CustomEndpointService(apifox_client),
            websocket_service=WebSocketService(apifox_client),
            branch_service=branch_service,
            scaffold_service=scaffold_svc,
            project_analysis_service=analysis_svc,
        )
