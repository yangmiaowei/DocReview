"""
校对插件基类与管道引擎
插件化管道架构：每个校对维度为独立插件，支持配置启用/禁用/排序
"""
import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from app.core.logging import get_logger
from app.core.config import settings
from app.models.models import IssueCategory, IssueSeverity

logger = get_logger(__name__)


@dataclass
class ProofreadIssueDTO:
    """校对问题数据传输对象"""
    category: IssueCategory
    severity: IssueSeverity
    original_text: str
    description: str
    suggested_text: Optional[str] = None
    position_start: Optional[int] = None
    position_end: Optional[int] = None
    line_number: Optional[int] = None
    context: Optional[str] = None
    rule_id: Optional[str] = None
    plugin_name: str = ""
    confidence: float = 1.0


@dataclass
class ProofreadContext:
    """校对上下文，在管道中传递"""
    text: str                                      # 待校对文本
    document_id: Optional[str] = None              # 文档ID
    task_id: Optional[str] = None                  # 任务ID
    issues: list[ProofreadIssueDTO] = field(default_factory=list)  # 发现的问题
    metadata: dict[str, Any] = field(default_factory=dict)         # 元数据
    chunks: list[str] = field(default_factory=list)                # 分段后的文本
    progress_callback: Optional[Callable[[float, str], None]] = None  # 进度回调


class BasePlugin(ABC):
    """
    校对插件基类
    所有校对插件必须继承此类并实现 proofread 方法
    """

    # 插件元信息（子类必须覆盖）
    name: str = "base"
    display_name: str = "基础插件"
    description: str = ""
    category: str = "traditional"  # traditional / ai
    version: str = "1.0.0"

    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        self._enabled = True

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._enabled = value

    @abstractmethod
    async def proofread(self, context: ProofreadContext) -> list[ProofreadIssueDTO]:
        """
        执行校对
        Args:
            context: 校对上下文
        Returns:
            发现的问题列表
        """
        raise NotImplementedError

    async def initialize(self) -> None:
        """插件初始化（加载模型/规则等）"""
        pass

    async def cleanup(self) -> None:
        """插件清理（释放资源）"""
        pass

    def validate_config(self) -> bool:
        """验证插件配置"""
        return True

    def __repr__(self) -> str:
        return f"<Plugin {self.name} v{self.version} enabled={self.enabled}>"


class PipelineEngine:
    """
    校对管道引擎
    负责按顺序执行所有启用的插件，收集结果
    """

    def __init__(self) -> None:
        self._plugins: list[tuple[int, BasePlugin]] = []  # (priority, plugin)
        self._initialized = False

    def register_plugin(self, plugin: BasePlugin, priority: int = 100) -> None:
        """
        注册插件
        Args:
            plugin: 插件实例
            priority: 优先级（越小越先执行）
        """
        self._plugins.append((priority, plugin))
        self._plugins.sort(key=lambda x: x[0])
        logger.info(
            f"注册插件: {plugin.name} (优先级: {priority})",
        )

    def unregister_plugin(self, plugin_name: str) -> None:
        """注销插件"""
        self._plugins = [
            (p, plugin) for p, plugin in self._plugins if plugin.name != plugin_name
        ]
        logger.info(f"注销插件: {plugin_name}")

    def get_plugin(self, name: str) -> Optional[BasePlugin]:
        """获取插件实例"""
        for _, plugin in self._plugins:
            if plugin.name == name:
                return plugin
        return None

    def list_plugins(self) -> list[dict[str, Any]]:
        """列出所有注册的插件"""
        return [
            {
                "name": plugin.name,
                "display_name": plugin.display_name,
                "description": plugin.description,
                "category": plugin.category,
                "version": plugin.version,
                "enabled": plugin.enabled,
                "priority": priority,
            }
            for priority, plugin in self._plugins
        ]

    async def initialize(self) -> None:
        """初始化所有插件"""
        for _, plugin in self._plugins:
            try:
                await plugin.initialize()
                logger.info(f"插件 {plugin.name} 初始化完成")
            except Exception as e:
                logger.error(f"插件 {plugin.name} 初始化失败: {e}")
                plugin.enabled = False
        self._initialized = True

    async def cleanup(self) -> None:
        """清理所有插件"""
        for _, plugin in self._plugins:
            try:
                await plugin.cleanup()
            except Exception as e:
                logger.error(f"插件 {plugin.name} 清理失败: {e}")

    async def execute(
        self,
        context: ProofreadContext,
        enabled_plugins: Optional[list[str]] = None,
    ) -> ProofreadContext:
        """
        执行校对管道
        Args:
            context: 校对上下文
            enabled_plugins: 指定启用的插件名称列表（可选）
        Returns:
            包含所有问题的上下文
        """
        if not self._initialized:
            await self.initialize()

        active_plugins = []
        for priority, plugin in self._plugins:
            if not plugin.enabled:
                continue
            if enabled_plugins and plugin.name not in enabled_plugins:
                continue
            active_plugins.append((priority, plugin))

        total_plugins = len(active_plugins)
        if total_plugins == 0:
            logger.warning("没有可用的校对插件")
            return context

        logger.info(
            f"开始校对管道，共 {total_plugins} 个插件",
        )

        semaphore = asyncio.Semaphore(
            max(1, int(getattr(settings, "PIPELINE_PLUGIN_MAX_CONCURRENT", 4)))
        )
        plugin_timeout_s = float(getattr(settings, "PIPELINE_PLUGIN_TIMEOUT", 180))

        completed = 0
        completed_lock = asyncio.Lock()

        async def _run_one(idx: int, plugin: BasePlugin) -> list[ProofreadIssueDTO]:
            nonlocal completed
            plugin_start = time.time()
            logger.info(f"执行插件: {plugin.name} ({idx + 1}/{total_plugins})")

            async with semaphore:
                try:
                    issues = await asyncio.wait_for(
                        plugin.proofread(context),
                        timeout=plugin_timeout_s,
                    )
                except asyncio.TimeoutError:
                    elapsed = time.time() - plugin_start
                    logger.error(
                        f"插件 {plugin.name} 超时 (>{plugin_timeout_s:.0f}s, 已耗时 {elapsed:.2f}s)，跳过该插件"
                    )
                    return []
                except Exception as e:
                    elapsed = time.time() - plugin_start
                    logger.error(
                        f"插件 {plugin.name} 执行出错 (耗时 {elapsed:.2f}s): {e}",
                        exc_info=True,
                    )
                    return []
                finally:
                    async with completed_lock:
                        completed += 1
                        progress = (completed / total_plugins) * 100
                    if context.progress_callback:
                        context.progress_callback(
                            progress, f"插件 {plugin.display_name} 完成"
                        )

            elapsed = time.time() - plugin_start
            logger.info(
                f"插件 {plugin.name} 完成: 发现 {len(issues)} 个问题, "
                f"耗时 {elapsed:.2f}s",
            )
            for issue in issues:
                issue.plugin_name = plugin.name
            return issues

        tasks = [
            asyncio.create_task(_run_one(idx, plugin))
            for idx, (_, plugin) in enumerate(active_plugins)
        ]
        results = await asyncio.gather(*tasks, return_exceptions=False)
        for issues in results:
            context.issues.extend(issues)

        logger.info(
            f"校对管道完成，共发现 {len(context.issues)} 个问题",
        )

        return context


# 全局管道引擎实例
pipeline_engine = PipelineEngine()
