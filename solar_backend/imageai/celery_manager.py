# celery_manager.py
import os
import subprocess
import threading
import time
import psutil
from django.db.models import Q


class CeleryManager:
    """简化的Celery服务管理器"""

    def __init__(self):
        self.celery_process = None
        self.is_running = False

    def start_celery(self):
        """启动Celery worker"""
        if self.is_celery_running():
            print("✅ Celery worker 已经在运行")
            return True

        try:
            print("🚀 启动 Celery worker...")
            # 使用正确的Django设置
            env = os.environ.copy()
            env.setdefault('DJANGO_SETTINGS_MODULE', 'solar_backend.settings')

            # 启动Celery worker（后台运行）
            self.celery_process = subprocess.Popen([
                'celery', '-A', 'solar_backend', 'worker',
                '--loglevel=info', '--pool=solo', '--concurrency=1',
                '--without-gossip', '--without-mingle', '--without-heartbeat'
            ], env=env)

            # 等待进程启动
            time.sleep(3)

            if self.is_celery_running():
                self.is_running = True
                print("✅ Celery worker 启动成功")
                # 启动监控线程
                threading.Thread(target=self._simple_monitor, daemon=True).start()
                return True
            else:
                print("❌ Celery worker 启动后未正常运行")
                return False

        except Exception as e:
            print(f"❌ 启动 Celery worker 失败: {e}")
            return False

    def stop_celery(self):
        """停止Celery worker"""
        if self.celery_process:
            print("🛑 停止 Celery worker...")
            self.celery_process.terminate()
            try:
                self.celery_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.celery_process.kill()
            self.celery_process = None
            self.is_running = False
            print("✅ Celery worker 已停止")

    def is_celery_running(self):
        """检查Celery是否在运行"""
        try:
            # 检查是否有celery worker进程
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    if proc.info['cmdline'] and any('celery' in cmd for cmd in proc.info['cmdline']):
                        if any('worker' in cmd for cmd in proc.info['cmdline']):
                            return True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            return False
        except Exception:
            # 如果psutil不可用，使用简单的进程检查
            try:
                result = subprocess.run([
                    'pgrep', '-f', 'celery.*worker'
                ], capture_output=True, text=True)
                return result.returncode == 0
            except:
                return False

    def has_pending_tasks(self):
        """检查是否有待处理的批量检测任务"""
        from .models import DetectionRecord

        pending_batches = DetectionRecord.objects.filter(
            detection_mode='batch',
            defect_type__isnull=True
        ).exists()

        return pending_batches

    def _simple_monitor(self):
        """简单的监控"""
        time.sleep(60)  # 等待1分钟后再检查

        max_wait_time = 3600  # 最大等待1小时
        start_time = time.time()

        while time.time() - start_time < max_wait_time:
            if not self.has_pending_tasks():
                print("💤 没有待处理任务，自动停止Celery worker")
                self.stop_celery()
                break
            time.sleep(60)  # 每分钟检查一次


# 全局Celery管理器实例
_celery_manager = None


def get_celery_manager():
    global _celery_manager
    if _celery_manager is None:
        _celery_manager = CeleryManager()
    return _celery_manager


def auto_start_celery_if_needed():
    """如果需要，自动启动Celery"""
    manager = get_celery_manager()

    # 检查是否有待处理任务
    has_pending = manager.has_pending_tasks()
    is_running = manager.is_celery_running()

    print(f"🔍 Celery状态检查: 待处理任务={has_pending}, 运行中={is_running}")

    if has_pending and not is_running:
        print("🔄 有待处理任务但Celery未运行，尝试启动...")
        return manager.start_celery()

    return False