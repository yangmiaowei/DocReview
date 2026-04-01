"""
校对管道引擎单元测试
"""
import pytest
import asyncio
from typing import Optional

from app.services.pipeline import (
    PipelineEngine,
    BasePlugin,
    ProofreadContext,
    ProofreadIssueDTO,
)
from app.models.models import IssueCategory, IssueSeverity


class MockPluginA(BasePlugin):
    name = "mock_a"
    display_name = "模拟插件 A"
    description = "测试用模拟插件 A"

    async def proofread(self, context: ProofreadContext) -> list[ProofreadIssueDTO]:
        return [
            ProofreadIssueDTO(
                category=IssueCategory.TYPO,
                severity=IssueSeverity.ERROR,
                original_text="错误A",
                description="模拟错误A",
            )
        ]


class MockPluginB(BasePlugin):
    name = "mock_b"
    display_name = "模拟插件 B"
    description = "测试用模拟插件 B"

    async def proofread(self, context: ProofreadContext) -> list[ProofreadIssueDTO]:
        return [
            ProofreadIssueDTO(
                category=IssueCategory.GRAMMAR,
                severity=IssueSeverity.WARNING,
                original_text="错误B",
                description="模拟错误B",
            )
        ]


class MockErrorPlugin(BasePlugin):
    name = "mock_error"
    display_name = "错误插件"
    description = "会抛出异常的测试插件"

    async def proofread(self, context: ProofreadContext) -> list[ProofreadIssueDTO]:
        raise RuntimeError("模拟插件错误")


class TestPipelineEngine:
    """校对管道引擎测试"""

    def test_register_plugin(self):
        """测试插件注册"""
        engine = PipelineEngine()
        plugin = MockPluginA()
        engine.register_plugin(plugin, priority=10)

        plugins = engine.list_plugins()
        assert len(plugins) == 1
        assert plugins[0]["name"] == "mock_a"

    def test_plugin_priority_ordering(self):
        """测试插件优先级排序"""
        engine = PipelineEngine()
        engine.register_plugin(MockPluginB(), priority=20)
        engine.register_plugin(MockPluginA(), priority=10)

        plugins = engine.list_plugins()
        assert plugins[0]["name"] == "mock_a"  # 优先级小的在前
        assert plugins[1]["name"] == "mock_b"

    def test_unregister_plugin(self):
        """测试插件注销"""
        engine = PipelineEngine()
        engine.register_plugin(MockPluginA(), priority=10)
        engine.register_plugin(MockPluginB(), priority=20)

        engine.unregister_plugin("mock_a")
        plugins = engine.list_plugins()
        assert len(plugins) == 1
        assert plugins[0]["name"] == "mock_b"

    def test_get_plugin(self):
        """测试获取插件"""
        engine = PipelineEngine()
        plugin = MockPluginA()
        engine.register_plugin(plugin, priority=10)

        found = engine.get_plugin("mock_a")
        assert found is plugin

        not_found = engine.get_plugin("nonexistent")
        assert not_found is None

    def test_execute_pipeline(self):
        """测试管道执行"""
        engine = PipelineEngine()
        engine.register_plugin(MockPluginA(), priority=10)
        engine.register_plugin(MockPluginB(), priority=20)

        ctx = ProofreadContext(text="测试文本")
        result = asyncio.get_event_loop().run_until_complete(engine.execute(ctx))

        assert len(result.issues) == 2
        # 检查插件名已填充
        assert result.issues[0].plugin_name == "mock_a"
        assert result.issues[1].plugin_name == "mock_b"

    def test_execute_with_filter(self):
        """测试指定插件执行"""
        engine = PipelineEngine()
        engine.register_plugin(MockPluginA(), priority=10)
        engine.register_plugin(MockPluginB(), priority=20)

        ctx = ProofreadContext(text="测试文本")
        result = asyncio.get_event_loop().run_until_complete(
            engine.execute(ctx, enabled_plugins=["mock_a"])
        )

        assert len(result.issues) == 1
        assert result.issues[0].plugin_name == "mock_a"

    def test_disabled_plugin_skipped(self):
        """测试禁用插件被跳过"""
        engine = PipelineEngine()
        plugin_a = MockPluginA()
        plugin_a.enabled = False
        engine.register_plugin(plugin_a, priority=10)
        engine.register_plugin(MockPluginB(), priority=20)

        ctx = ProofreadContext(text="测试文本")
        result = asyncio.get_event_loop().run_until_complete(engine.execute(ctx))

        assert len(result.issues) == 1
        assert result.issues[0].plugin_name == "mock_b"

    def test_error_plugin_does_not_break_pipeline(self):
        """测试单个插件出错不影响其他插件"""
        engine = PipelineEngine()
        engine.register_plugin(MockPluginA(), priority=10)
        engine.register_plugin(MockErrorPlugin(), priority=15)
        engine.register_plugin(MockPluginB(), priority=20)

        ctx = ProofreadContext(text="测试文本")
        result = asyncio.get_event_loop().run_until_complete(engine.execute(ctx))

        # 错误插件不影响其他插件的结果
        assert len(result.issues) == 2

    def test_empty_pipeline(self):
        """测试空管道"""
        engine = PipelineEngine()
        ctx = ProofreadContext(text="测试文本")
        result = asyncio.get_event_loop().run_until_complete(engine.execute(ctx))

        assert len(result.issues) == 0

    def test_progress_callback(self):
        """测试进度回调"""
        engine = PipelineEngine()
        engine.register_plugin(MockPluginA(), priority=10)
        engine.register_plugin(MockPluginB(), priority=20)

        progress_updates = []

        def on_progress(progress: float, message: str):
            progress_updates.append((progress, message))

        ctx = ProofreadContext(text="测试文本", progress_callback=on_progress)
        asyncio.get_event_loop().run_until_complete(engine.execute(ctx))

        assert len(progress_updates) == 2
        assert progress_updates[-1][0] == 100.0  # 最后一次应该是 100%
