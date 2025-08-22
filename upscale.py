import pandas as pd
import subprocess
import os

video_input_dir = "./mp4"
video_output_dir = "./mp4_bicubic"
os.makedirs(video_output_dir, exist_ok=True)

df = pd.read_csv("mos_files/LIVE-Meta-Gaming_metadata.csv")
total_video = len(df)

for index, row in df.iterrows():
    filename = row['Filename']
    true_width = row['TrueWidth']
    true_height = row['TrueHeight']
    display_width = row['DisplayWidth']
    display_height = row['DisplayHeight']

    input_file_path = os.path.join(video_input_dir, filename)
    if not os.path.exists(input_file_path):
        print(f"警告：找不到影片檔案 {input_file_path}，跳過。")
        continue

    output_file_path = os.path.join(video_output_dir, filename)
    if os.path.exists(output_file_path):
        print(f"檔案 {output_file_path} 已存在，跳過。")
        continue

    ffmpeg_command = [
        "ffmpeg",
        "-i", input_file_path,
        "-vf", f"scale={display_width}:{display_height}:flags=bicubic",
        "-c:v", "libx264",
        "-preset", "veryslow",
        "-qp", "0",
        output_file_path,
    ]

    # 執行 FFmpeg 指令
    try:
        print(f"[{index + 1}/{total_video}] 正在處理 {filename} ...")
        subprocess.run(ffmpeg_command, check=True)
        print(f"已成功將 {filename} 放大並儲存至 {output_file_path}")
    except subprocess.CalledProcessError as e:
        print(f"處理 {filename} 時發生錯誤: {e}")
    
print("\n所有影片處理完成。")
