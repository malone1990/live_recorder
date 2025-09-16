import subprocess
import shutil
from datetime import timedelta

class AdProcessor:
    def __init__(self, black_duration, pixel_threshold, min_ad_duration, max_ad_duration):
        self.black_duration = black_duration
        self.pixel_threshold = pixel_threshold
        self.min_ad_duration = min_ad_duration
        self.max_ad_duration = max_ad_duration
    
    def format_time(self, seconds):
        """将秒数格式化为HH:MM:SS.xxx格式"""
        return str(timedelta(seconds=seconds)).replace(',', '.')[:11]
    
    def detect_black_frames(self, input_file):
        """检测视频中的黑场时段"""
        print(f"正在检测视频 {input_file} 中的黑场...")
        
        cmd = [
            "ffprobe",
            "-headers", "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36\r\nReferer: https://www.sxrtv.com/\r\n",
            "-v", "error",
            "-f", "lavfi",
            f"-i", f"movie={input_file},blackdetect=d={self.black_duration}:pix_th={self.pixel_threshold}",
            "-show_entries", "tags=lavfi.black_start,lavfi.black_end",
            "-of", "csv=p=0"
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            black_periods = []
            for line in result.stdout.strip().splitlines():
                if ',' in line:
                    start, end = line.split(',')
                    black_periods.append((float(start), float(end)))
            
            print(f"检测到 {len(black_periods)} 个黑场时段")
            return black_periods
        
        except subprocess.CalledProcessError as e:
            print(f"检测黑场时出错: {e.stderr}")
            return []
    
    def infer_ad_periods(self, black_periods):
        """根据黑场推断广告时段"""
        ad_periods = []
        
        # 成对处理黑场时段（广告通常在两个黑场之间）
        for i in range(0, len(black_periods) - 1, 2):
            black_end = black_periods[i][1]
            next_black_start = black_periods[i+1][0]
            
            ad_duration = next_black_start - black_end
            
            if self.min_ad_duration <= ad_duration <= self.max_ad_duration:
                ad_periods.append((black_end, next_black_start))
                print(f"推断广告时段: {self.format_time(black_end)} - {self.format_time(next_black_start)} "
                      f"({ad_duration:.2f}秒)")
        
        return ad_periods
    
    def remove_ads(self, input_file, output_file, ad_periods):
        """使用FFmpeg删除广告"""
        if not ad_periods:
            print("没有检测到广告，直接复制原视频")
            cmd = [
                "ffmpeg",
                "-i", input_file,
                "-c", "copy",
                "-y",
                output_file
            ]
            subprocess.run(cmd, check=True)
            return True
        
        # 构建滤镜参数
        filter_complex = []
        video_streams = []
        audio_streams = []
        current_time = 0.0
        
        # 处理每个广告时段
        for ad_start, ad_end in ad_periods:
            if ad_start > current_time:
                vid_idx = len(video_streams)
                aud_idx = len(audio_streams)
                
                filter_complex.append(
                    f"[0:v]trim={self.format_time(current_time)}:{self.format_time(ad_start)},"
                    f"setpts=PTS-STARTPTS[v{vid_idx}]"
                )
                filter_complex.append(
                    f"[0:a]atrim={self.format_time(current_time)}:{self.format_time(ad_start)},"
                    f"asetpts=PTS-STARTPTS[a{aud_idx}]"
                )
                
                video_streams.append(f"[v{vid_idx}]")
                audio_streams.append(f"[a{aud_idx}]")
            
            current_time = ad_end
            print(f"已跳过广告: {self.format_time(ad_start)} - {self.format_time(ad_end)}")
        
        # 处理最后一个广告后的片段
        duration_cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            input_file
        ]
        duration = float(subprocess.check_output(duration_cmd, text=True))
        
        if current_time < duration:
            vid_idx = len(video_streams)
            aud_idx = len(audio_streams)
            
            filter_complex.append(
                f"[0:v]trim={self.format_time(current_time)}:{self.format_time(duration)},"
                f"setpts=PTS-STARTPTS[v{vid_idx}]"
            )
            filter_complex.append(
                f"[0:a]atrim={self.format_time(current_time)}:{self.format_time(duration)},"
                f"asetpts=PTS-STARTPTS[a{aud_idx}]"
            )
            
            video_streams.append(f"[v{vid_idx}]")
            audio_streams.append(f"[a{aud_idx}]")
        
        # 拼接所有流
        if video_streams and audio_streams:
            concat_filter = f"{''.join(video_streams)}{''.join(audio_streams)}"
            concat_filter += f"concat=n={len(video_streams)}:v=1:a=1[v][a]"
            filter_complex.append(concat_filter)
            
            cmd = [
                "ffmpeg",
                "-i", input_file,
                "-filter_complex", ";".join(filter_complex),
                "-map", "[v]",
                "-map", "[a]",
                "-c:v", "libx264",
                "-c:a", "aac",
                "-crf", "23",
                "-y",
                output_file
            ]
            
            print("正在处理视频，移除广告...")
            try:
                subprocess.run(cmd, check=True)
                print(f"处理完成，输出文件: {output_file}")
                return True
            except subprocess.CalledProcessError as e:
                print(f"处理视频时出错: {e}")
                return False
        else:
            print("没有可保留的视频内容，取消处理")
            return False
    
    def process(self, input_file, output_file):
        """完整广告处理流程：检测黑场→推断广告→删除广告"""
        black_periods = self.detect_black_frames(input_file)
        if not black_periods:
            print("未检测到黑场，不处理广告")
            shutil.copy2(input_file, output_file)
            return
        
        ad_periods = self.infer_ad_periods(black_periods)
        self.remove_ads(input_file, output_file, ad_periods)