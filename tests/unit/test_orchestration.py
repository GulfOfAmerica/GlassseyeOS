"""Unit tests for task orchestration"""

import pytest
import asyncio
from glasseye_os.core.orchestration.tasks import (
    TaskOrchestrator,
    TaskStatus,
    TaskPriority,
    Task,
)


async def dummy_task(value: int) -> int:
    """Dummy task for testing"""
    await asyncio.sleep(0.1)
    return value * 2


async def failing_task() -> None:
    """Task that always fails"""
    raise ValueError("Task failed")


@pytest.mark.asyncio
async def test_orchestrator_initialization():
    """Test orchestrator initialization"""
    orchestrator = TaskOrchestrator(
        max_concurrent_tasks=10,
        default_timeout=60,
    )
    
    assert orchestrator.max_concurrent_tasks == 10
    assert orchestrator.default_timeout == 60
    assert not orchestrator._running


@pytest.mark.asyncio
async def test_orchestrator_start_stop():
    """Test starting and stopping orchestrator"""
    orchestrator = TaskOrchestrator()
    
    await orchestrator.start()
    assert orchestrator._running
    
    await orchestrator.stop()
    assert not orchestrator._running


@pytest.mark.asyncio
async def test_submit_task():
    """Test task submission"""
    orchestrator = TaskOrchestrator()
    await orchestrator.start()
    
    task_id = orchestrator.submit_task(
        dummy_task,
        42,
        name="test_task",
        priority=TaskPriority.HIGH,
    )
    
    assert task_id is not None
    assert task_id in orchestrator._tasks
    
    task = orchestrator._tasks[task_id]
    assert task.name == "test_task"
    assert task.priority == TaskPriority.HIGH
    
    await orchestrator.stop()


@pytest.mark.asyncio
async def test_task_execution():
    """Test task execution"""
    orchestrator = TaskOrchestrator()
    await orchestrator.start()
    
    task_id = orchestrator.submit_task(dummy_task, 10)
    
    await asyncio.sleep(0.5)
    
    status = orchestrator.get_task_status(task_id)
    assert status == TaskStatus.COMPLETED
    
    result = orchestrator.get_task_result(task_id)
    assert result == 20
    
    await orchestrator.stop()


@pytest.mark.asyncio
async def test_task_failure():
    """Test task failure handling"""
    orchestrator = TaskOrchestrator(max_retries=0)
    await orchestrator.start()
    
    task_id = orchestrator.submit_task(failing_task)
    
    await asyncio.sleep(0.5)
    
    status = orchestrator.get_task_status(task_id)
    assert status == TaskStatus.FAILED
    
    task = orchestrator._tasks[task_id]
    assert task.error is not None
    
    await orchestrator.stop()


@pytest.mark.asyncio
async def test_task_priority():
    """Test task priority ordering"""
    orchestrator = TaskOrchestrator(max_concurrent_tasks=1)
    await orchestrator.start()
    
    low_id = orchestrator.submit_task(
        dummy_task, 1,
        priority=TaskPriority.LOW
    )
    high_id = orchestrator.submit_task(
        dummy_task, 2,
        priority=TaskPriority.HIGH
    )
    
    await asyncio.sleep(0.3)
    
    high_status = orchestrator.get_task_status(high_id)
    assert high_status in [TaskStatus.RUNNING, TaskStatus.COMPLETED]
    
    await orchestrator.stop()


@pytest.mark.asyncio
async def test_orchestrator_statistics():
    """Test orchestrator statistics"""
    orchestrator = TaskOrchestrator()
    await orchestrator.start()
    
    orchestrator.submit_task(dummy_task, 1)
    orchestrator.submit_task(dummy_task, 2)
    
    stats = orchestrator.get_statistics()
    
    assert "total_tasks" in stats
    assert "queued_tasks" in stats
    assert stats["total_tasks"] >= 2
    
    await orchestrator.stop()
