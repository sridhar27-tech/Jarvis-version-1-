from datetime import datetime, timedelta
import importlib.util
import pathlib
import unittest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "core" / "scheduler.py"
_SPEC = importlib.util.spec_from_file_location("jarvis_scheduler", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
TaskScheduler = _MOD.TaskScheduler


class TestTaskScheduler(unittest.TestCase):
    def test_add_pause_resume_run_delete(self):
        sched = TaskScheduler()
        counter = {"runs": 0}

        def tick():
            counter["runs"] += 1

        job = sched.add_job("heartbeat", interval_seconds=5, callback=tick)
        self.assertEqual(len(sched.list_jobs()), 1)

        future = datetime.utcnow() + timedelta(seconds=10)
        self.assertEqual(sched.run_pending(now=future), 1)
        self.assertEqual(counter["runs"], 1)

        paused = sched.pause_job(job.job_id)
        self.assertTrue(paused["paused"])
        self.assertEqual(sched.run_pending(now=future + timedelta(seconds=20)), 0)

        resumed = sched.resume_job(job.job_id)
        self.assertFalse(resumed["paused"])
        self.assertTrue(sched.delete_job(job.job_id))
        self.assertEqual(len(sched.list_jobs()), 0)


if __name__ == "__main__":
    unittest.main()
