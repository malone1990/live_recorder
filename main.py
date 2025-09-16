import argparse
# import schedule
import time
from config import *
from recorder import LiveRecorder
from ad_processor import AdProcessor
from file_cleaner import FileCleaner
from utils import calculate_duration, get_latest_stream_url  # 导入动态获取函数

def main():
    parser = argparse.ArgumentParser(description='直播录制与广告处理工具，带动态获取流地址功能')
    # 移除stream_url参数，改为自动获取
    parser.add_argument('--record-dir', default=DEFAULT_RECORD_DIR,
                      help=f'录制文件保存目录，默认: {DEFAULT_RECORD_DIR}')
    parser.add_argument('--output-dir', default=DEFAULT_OUTPUT_DIR,
                      help=f'处理后文件保存目录，默认: {DEFAULT_OUTPUT_DIR}')
    parser.add_argument('--start-time', default=DEFAULT_START_TIME,
                      help=f'开始录制时间，格式HH:MM，默认: {DEFAULT_START_TIME}')
    parser.add_argument('--end-time', default=DEFAULT_END_TIME,
                      help=f'结束录制时间，格式HH:MM，默认: {DEFAULT_END_TIME}')
    parser.add_argument('--black-duration', type=float, default=DEFAULT_BLACK_DURATION,
                      help=f'黑场持续时间阈值(秒)，默认: {DEFAULT_BLACK_DURATION}')
    parser.add_argument('--pixel-threshold', type=float, default=DEFAULT_PIXEL_THRESHOLD,
                      help=f'像素阈值，默认: {DEFAULT_PIXEL_THRESHOLD}')
    parser.add_argument('--min-ad', type=float, default=DEFAULT_MIN_AD_DURATION,
                      help=f'最小广告时长(秒)，默认: {DEFAULT_MIN_AD_DURATION}')
    parser.add_argument('--max-ad', type=float, default=DEFAULT_MAX_AD_DURATION,
                      help=f'最大广告时长(秒)，默认: {DEFAULT_MAX_AD_DURATION}')
    parser.add_argument('--retention-days', type=int, default=RETENTION_DAYS,
                      help=f'文件保留天数，默认: {RETENTION_DAYS}')
    
    args = parser.parse_args()
    
    # 计算录制时长
    duration = calculate_duration(args.start_time, args.end_time)
    print(f"计算得出录制时长: {duration}秒 ({duration/60:.1f}分钟)")
    
    # 初始化广告处理器
    ad_processor = AdProcessor(
        black_duration=args.black_duration,
        pixel_threshold=args.pixel_threshold,
        min_ad_duration=args.min_ad,
        max_ad_duration=args.max_ad
    )
    
    # 动态获取最新直播流地址（首次检查）
    stream_url = get_latest_stream_url()
    if not stream_url:
        print("无法获取直播流地址，程序退出")
        return
    
    # 初始化录制器
    recorder = LiveRecorder(
        stream_url=stream_url,
        record_dir=args.record_dir,
        output_dir=args.output_dir,
        ad_processor=ad_processor
    )
    
    # 初始化文件清理器
    file_cleaner = FileCleaner(retention_days=args.retention_days)
    
    # 设置定时清理任务（每天凌晨2点执行）
    # schedule.every().day.at("02:00").do(
    #     lambda: file_cleaner.clean_old_files(args.record_dir)
    # )
    # schedule.every().day.at("02:30").do(
    #     lambda: file_cleaner.clean_old_files(args.output_dir)
    # )
    
    # 设置定时录制任务（包装函数，支持异常捕获）
    def recording_job():
        try:
            print(f"[{time.ctime()}] 开始执行录制任务...")
            # 执行录制（recorder内部会再次获取最新地址）
            success = recorder.record(duration)
            if success:
                print(f"[{time.ctime()}] 录制任务执行成功")
            else:
                print(f"[{time.ctime()}] 录制任务执行失败")
        except Exception as e:
            print(f"[{time.ctime()}] 录制任务异常: {str(e)}")
    
    # schedule.every().day.at(args.start_time).do(recording_job)
    
    print(f"直播录制服务已启动")
    print(f"每日 {args.start_time} 开始录制，{args.end_time} 结束，时长 {duration} 秒")
    print(f"录制文件保存到: {args.record_dir}")
    print(f"处理后文件保存到: {args.output_dir}")
    print(f"文件保留 {args.retention_days} 天")
    print("按 Ctrl+C 停止服务...")
    
    try:
        recording_job()
        # while True:
        #     schedule.run_pending()
        #     time.sleep(10)  # 每10秒检查一次任务
    except KeyboardInterrupt:
        print("\n服务已停止")

if __name__ == "__main__":
    main()