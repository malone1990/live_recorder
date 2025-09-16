import subprocess
import os,  time
import shutil
from datetime import datetime
from config import RETRY_ATTEMPTS, RETRY_DELAY
from utils import get_latest_stream_url  # 导入动态获取函数

class LiveRecorder:
    def __init__(self, stream_url, record_dir, output_dir, ad_processor):
        self.stream_url = stream_url  # 初始流地址（可能会更新）
        self.record_dir = record_dir
        self.output_dir = output_dir
        self.ad_processor = ad_processor  # 注入广告处理器实例
    
    def is_stream_available(self):
        """检查直播流是否可用"""
        try:
            # 带请求头的ffprobe命令（模拟浏览器）
            cmd = [
                "ffprobe",
                "-headers", "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36\r\nReferer: https://www.sxrtv.com/\r\n",
                "-v", "error",
                "-show_entries", "stream=codec_type",
                "-i", self.stream_url
            ]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, Exception) as e:
            print(f"检查直播流可用性时出错: {e}")
            return False
    
    def record(self, duration):
        """录制直播流（录制前再次获取最新地址）"""
        # 1. 录制前更新最新流地址（防止地址过期）
        self.stream_url = get_latest_stream_url()
        if not self.stream_url:
            print("录制前获取最新流地址失败，取消录制")
            return False
        
        # 2. 创建存储目录
        os.makedirs(self.record_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 3. 生成带时间戳的文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        raw_file = f"{self.record_dir}/live_{timestamp}.mp4"
        processed_file = f"{self.output_dir}/live_{timestamp}_processed.mp4"
        
        # 4. 带重试的录制逻辑
        for attempt in range(RETRY_ATTEMPTS):
            if not self.is_stream_available():
                print(f"直播流不可用，第 {attempt+1} 次尝试失败")
                if attempt < RETRY_ATTEMPTS - 1:
                    print(f"{RETRY_DELAY}秒后重试...")
                    time.sleep(RETRY_DELAY)
                continue
            
            print(f"开始录制直播 (第 {attempt+1} 次尝试): {raw_file}")
            # 带请求头的ffmpeg录制命令（关键：模拟浏览器避免403）
            cmd = [
                "ffmpeg",
                "-headers", "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36\r\nReferer: https://www.sxrtv.com/\r\n",
                "-i", self.stream_url,
                "-t", str(duration),
                "-c", "copy",
                "-y",
                raw_file
            ]
            
            try:
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                if result.returncode == 0:
                    print(f"录制完成: {raw_file}")
                    # 调用广告处理器处理视频
                    self.ad_processor.process(raw_file, processed_file)
                    return True
                else:
                    print(f"录制失败，返回码: {result.returncode}, 错误信息: {result.stderr}")
                    if attempt < RETRY_ATTEMPTS - 1:
                        print(f"{RETRY_DELAY}秒后重试...")
                        time.sleep(RETRY_DELAY)
                        
            except Exception as e:
                print(f"录制过程中发生错误: {e}")
                if attempt < RETRY_ATTEMPTS - 1:
                    print(f"{RETRY_DELAY}秒后重试...")
                    time.sleep(RETRY_DELAY)
        
        print(f"已达到最大重试次数 ({RETRY_ATTEMPTS}次)，录制失败")
        return False