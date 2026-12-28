import shutil
import os
from datetime import datetime

class BackupManager:
    def __init__(self, backup_dir='backups'):
        self.backup_dir = backup_dir
        os.makedirs(backup_dir, exist_ok=True)
    
    def create_backup(self, source_path: str):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_name = f'backup_{timestamp}.tar.gz'
        backup_path = os.path.join(self.backup_dir, backup_name)
        shutil.make_archive(backup_path.replace('.tar.gz', ''), 'gztar', source_path)
        return backup_path
