import os
from datetime import datetime, timedelta

class FileCleaner:
    def __init__(self, retention_days):
        self.retention_days = retention_days
    
    def clean_old_files(self, directory):
        """清理目录下超过保留天数的文件"""
        if not os.path.exists(directory):
            print(f"目录不存在，无需清理: {directory}")
            return
        
        cutoff_time = datetime.now() - timedelta(days=self.retention_days)
        file_count = 0
        total_size = 0
        
        for filename in os.listdir(directory):
            file_path = os.path.join(directory, filename)
            if os.path.isfile(file_path):
                # 获取文件修改时间
                file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                if file_mtime < cutoff_time:
                    try:
                        file_size = os.path.getsize(file_path)
                        os.remove(file_path)
                        file_count += 1
                        total_size += file_size
                        print(f"已删除过期文件: {file_path}")
                    except Exception as e:
                        print(f"删除文件 {file_path} 时出错: {e}")
        
        # 转换为MB显示
        total_size_mb = total_size / (1024 * 1024)
        print(f"清理完成: 共删除 {file_count} 个文件，释放 {total_size_mb:.2f} MB 空间")