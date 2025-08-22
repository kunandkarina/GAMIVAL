#!/bin/bash

# 設定輸出 CSV 檔案名稱
output_csv="FR.csv"

# 寫入 CSV 檔案的標頭 - 新增 SSIM 欄位
echo "filename,psnr,ssim,VMAF" > "$output_csv"

# 尋找所有非原始（pristine）的 mp4 檔案
# 將迴圈改為遍歷整個 mp4 目錄
for distorted_video in ./mp4_bicubic/*.mp4; do
    # 檢查檔案是否為原始影片，如果是則跳過
    if [[ "$distorted_video" == *"pristine"* ]]; then
        continue
    fi
    
    # 檢查檔案是否存在，以防通配符沒有匹配到任何東西
    if [ ! -f "$distorted_video" ]; then
        continue
    fi

    # 取得檔案名稱中不含品質資訊的部分，用於尋找對應的原始影片
    base_name=$(echo "$distorted_video" | sed 's/^\.\/mp4_bicubic\/\(.*\)_[^_]*_\.mp4$/\1/')
    
    # 檢查是否成功解析出 base_name
    if [ -z "$base_name" ]; then
        echo "警告：無法解析檔案名稱 $distorted_video，跳過..."
        continue
    fi

    # 找到對應的原始影片檔案
    pristine_video="./mp4_bicubic/${base_name}_pristine_.mp4"

    # 檢查原始影片是否存在
    if [ ! -f "$pristine_video" ]; then
        echo "警告：找不到原始影片 $pristine_video，跳過 $distorted_video"
        continue
    fi

    echo "正在計算影片 $distorted_video 的 PSNR、SSIM 和 VMAF..."

    echo "$pristine_video and $distorted_video"

    # 執行 FFmpeg 計算 PSNR，捕獲控制台輸出
    temp_psnr_log="temp_psnr.log"
    ffmpeg_psnr_output=$(ffmpeg -i "$distorted_video" -i "$pristine_video" -filter_complex "[0:v]setpts=PTS-STARTPTS[v0];[1:v]setpts=PTS-STARTPTS[v1];[v0][v1]psnr=stats_file=$temp_psnr_log" -f null - 2>&1)
    # 從 FFmpeg 控制台輸出中提取 PSNR 平均值
    psnr_value=$(echo "$ffmpeg_psnr_output" | grep -oP 'average:\K[0-9]+\.[0-9]+')

    # 執行 FFmpeg 計算 SSIM，捕獲控制台輸出
    temp_ssim_log="temp_ssim.log"
    ffmpeg_ssim_output=$(ffmpeg -i "$distorted_video" -i "$pristine_video" -lavfi "[0:v]setpts=PTS-STARTPTS[v0];[1:v]setpts=PTS-STARTPTS[v1];[v0][v1]ssim=stats_file=$temp_ssim_log" -f null - 2>&1)
    # 從 FFmpeg 控制台輸出中提取 SSIM 平均值
    ssim_value=$(echo "$ffmpeg_ssim_output" | grep -oP 'All:\K[0-9]+\.[0-9]+' | tail -1)

    temp_vmaf_log="vmaf_scores.log"
    ffmpeg_vmaf_output=$(ffmpeg -i "$distorted_video" -i "$pristine_video" -lavfi "[0:v]setpts=PTS-STARTPTS[v0];[1:v]setpts=PTS-STARTPTS[v1];[v0][v1]libvmaf=log_path=$temp_vmaf_log:log_fmt=json" -f null - 2>&1)
    vmaf_value=$(jq -r '.pooled_metrics.vmaf.mean' "$temp_vmaf_log")

    # 將結果寫入 CSV 檔案 - 新增 SSIM 值
    echo "$distorted_video,$psnr_value,$ssim_value,$vmaf_value" >> "$output_csv"

    # 移除臨時檔案
    rm -f "$temp_psnr_log" "$temp_ssim_log" "$temp_vmaf_log"

done

echo "所有 PSNR、SSIM 和 VMAF 計算已完成，結果已儲存至 $output_csv"