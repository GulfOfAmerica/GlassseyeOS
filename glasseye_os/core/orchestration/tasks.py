"""Task orchestration engine"""

import asyncio
import uuid
from typing import Dict, Any, Optional, List, Callable, Awaitable
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, field
from collections import defaultdict
import heapq

from glasseye_os.core.logging import get_logger


logger = get_logger(__name__)


class TaskStatus(str, Enum):
    """Task execution status"""
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class TaskPriority(int, Enum):
    """Task priority levels"""
    CRITICAL = 0
    HIGH = 1
    NORMAL = 2
    LOW = 3
    BACKGROUND = 4


@dataclass
class Task:
    """Task definition"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    func: Optional[Callable[..., Awaitable[Any]]] = None
    args: tuple = field(default_factory=tuple)
    kwargs: Dict[str, Any] = field(default_factory=dict)
    priority: TaskPriority = TaskPriority.NORMAL
    timeout: int = 3600
    max_retries: int = 3
    retry_count: int = 0
    dependencies: List[str] = field(default_factory=list)
    
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Any = None
    error: Optional[str] = None
    
    def __lt__(self, other: "Task") -> bool:
        """Compare tasks by priority for heap queue"""
        return self.priority.value < other.priority.value


class TaskOrchestrator:
    """Orchestrate task execution with dependencies and priorities"""
    
    def __init__(
        self,
        max_concurrent_tasks: int = 50,
        default_timeout: int = 3600,
        max_retries: int = 3,
    ):
        self.max_concurrent_tasks = max_concurrent_tasks
        self.default_timeout = default_timeout
        self.max_retries = max_retries
        
        self._tasks: Dict[str, Task] = {}
        self._queue: List[Task] = []
        self._running_tasks: Dict[str, asyncio.Task] = {}
        self._completed_tasks: List[str] = []
        self._failed_tasks: List[str] = []
        
        self._running = False
        self._orchestrator_task: Optional[asyncio.Task] = None
        self._semaphore = asyncio.Semaphore(max_concurrent_tasks)
    
    async def start(self) -> None:
        """Start the orchestrator"""
        if self._running:
            logger.warning("Orchestrator already running")
            return
        
        self._running = True
        self._orchestrator_task = asyncio.create_task(self._orchestration_loop())
        logger.info("Task orchestrator started", max_concurrent=self.max_concurrent_tasks)
    
    async def stop(self) -> None:
        """Stop the orchestrator"""
        self._running = False
        
        # Cancel running tasks
        for task_id, task in self._running_tasks.items():
            task.cancel()
            logger.info("Cancelling task", task_id=task_id)
        
        # Wait for orchestrator to stop
        if self._orchestrator_task:
            self._orchestrator_task.cancel()
            try:
                await self._orchestrator_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Task orchestrator stopped")
    
    def submit_task(
        self,
        func: Callable[..., Awaitable[Any]],
        *args: Any,
        name: str = "",
        priority: TaskPriority = TaskPriority.NORMAL,
        timeout: Optional[int] = None,
        dependencies: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> str:
        """Submit a task for execution"""
        task = Task(
            name=name or func.__name__,
            func=func,
            args=args,
            kwargs=kwargs,
            priority=priority,
            timeout=timeout or self.default_timeout,
            max_retries=self.max_retries,
            dependencies=dependencies or [],
        )
        
        self._tasks[task.id] = task
        task.status = TaskStatus.QUEUED
        heapq.heappush(self._queue, task)
        
        logger.info(
            "Task submitted",
            task_id=task.id,
            name=task.name,
            priority=task.priority.name,
        )
        
        return task.id
    
    async def _orchestration_loop(self) -> None:
        """Main orchestration loop"""
        while self._running:
            try:
                await self._process_queue()
                await asyncio.sleep(0.1)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Orchestration loop error", error=str(e), exc_info=True)
                await asyncio.sleep(1)
    
    async def _process_queue(self) -> None:
        """Process queued tasks"""
        while self._queue and len(self._running_tasks) < self.max_concurrent_tasks:
            task = heapq.heappop(self._queue)
            
            # Check dependencies
            if not self._dependencies_met(task):
                heapq.heappush(self._queue, task)
                break
            
            # Execute task
            await self._execute_task(task)
    
    def _dependencies_met(self, task: Task) -> bool:
        """Check if task dependencies are met"""
        for dep_id in task.dependencies:
            if dep_id not in self._completed_tasks:
                dep_task = self._tasks.get(dep_id)
                if not dep_task or dep_task.status != TaskStatus.COMPLETED:
                    return False
        return True
    
    async def _execute_task(self, task: Task) -> None:
        """Execute a single task"""
        async with self._semaphore:
            task.status = TaskStatus.RUNNING
            task.started_at = datetime.utcnow()
            
            logger.info("Task started", task_id=task.id, name=task.name)
            
            try:
                if task.func:
                    task_coro = task.func(*task.args, **task.kwargs)
                    task.result = await asyncio.wait_for(
                        task_coro,
                        timeout=task.timeout
                    )
                
                task.status = TaskStatus.COMPLETED
                task.completed_at = datetime.utcnow()
                self._completed_tasks.append(task.id)
                
                logger.info(
                    "Task completed",
                    task_id=task.id,
                    name=task.name,
                    duration=(task.completed_at - task.started_at).total_seconds(),
                )
                
            except asyncio.TimeoutError:
                task.status = TaskStatus.TIMEOUT
                task.error = f"Task timed out after {task.timeout}s"
                self._failed_tasks.append(task.id)
                
                logger.error("Task timeout", task_id=task.id, name=task.name)
                
                if task.retry_count < task.max_retries:
                    await self._retry_task(task)
                
            except Exception as e:
                task.status = TaskStatus.FAILED
                task.error = str(e)
                task.completed_at = datetime.utcnow()
                self._failed_tasks.append(task.id)
                
                logger.error(
                    "Task failed",
                    task_id=task.id,
                    name=task.name,
                    error=str(e),
                    exc_info=True,
                )
                
                if task.retry_count < task.max_retries:
                    await self._retry_task(task)
    
    async def _retry_task(self, task: Task) -> None:
        """Retry a failed task"""
        task.retry_count += 1
        task.status = TaskStatus.QUEUED
        
        backoff = 2 ** task.retry_count
        await asyncio.sleep(backoff)
        
        heapq.heappush(self._queue, task)
        
        logger.info(
            "Task retry scheduled",
            task_id=task.id,
            retry_count=task.retry_count,
            backoff=backoff,
        )
    
    def get_task_status(self, task_id: str) -> Optional[TaskStatus]:
        """Get task status"""
        task = self._tasks.get(task_id)
        return task.status if task else None
    
    def get_task_result(self, task_id: str) -> Any:
        """Get task result"""
        task = self._tasks.get(task_id)
        return task.result if task else None
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get orchestrator statistics"""
        return {
            "total_tasks": len(self._tasks),
            "queued_tasks": len(self._queue),
            "running_tasks": len(self._running_tasks),
            "completed_tasks": len(self._completed_tasks),
            "failed_tasks": len(self._failed_tasks),
            "max_concurrent": self.max_concurrent_tasks,
        }
