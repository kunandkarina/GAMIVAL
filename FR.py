#!/usr/bin/env python3
"""
Full Reference Video Quality Assessment
計算 PSNR、SSIM 和 VMAF 的逐幀品質指標
"""

import os
import re
import csv
import subprocess
import json
import tempfile
from pathlib import Path
from typing import List, Tuple, Dict, Optional

class FullReferenceVideoQuality:
    def __init__(self, mp4_dir: str = "./mp4_bicubic", output_base_dir: str = "./FR_frame", skip_existing: bool = True):
        """
        初始化 Full Reference Video Quality Assessment
        
        Args:
            mp4_dir: 包含影片檔案的目錄
            output_base_dir: 輸出結果的基礎目錄
            skip_existing: 是否跳過已存在的結果
        """
        self.mp4_dir = Path(mp4_dir)
        self.output_base_dir = Path(output_base_dir)
        self.output_base_dir.mkdir(exist_ok=True)
        self.skip_existing = skip_existing
        
    def is_already_processed(self, full_name: str) -> bool:
        """
        檢查是否已經處理過該影片
        
        Args:
            full_name: 完整名稱（包含 bitrate）
            
        Returns:
            如果已處理則返回 True
        """
        if not self.skip_existing:
            return False
            
        output_dir = self.output_base_dir / full_name
        csv_path = output_dir / f"{full_name}_quality_metrics.csv"
        
        # 檢查 CSV 檔案是否存在且不為空
        if csv_path.exists() and csv_path.stat().st_size > 0:
            # 額外檢查 CSV 檔案是否有內容（除了標頭）
            try:
                with open(csv_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    # 如果有標頭行加至少一行數據，認為已處理
                    if len(lines) >= 2:
                        return True
            except:
                pass
                
        return False
        
    def extract_base_name(self, video_path: str) -> str:
        """
        從影片檔案路徑提取包含 bitrate 的完整名稱
        例如：a91_1_832x360_30_500kbps_.mp4 -> a91_1_832x360_30_500kbps
        
        Args:
            video_path: 影片檔案路徑
            
        Returns:
            包含 bitrate 的完整名稱
        """
        filename = Path(video_path).name
        # 移除 .mp4 擴展名和末尾的下劃線
        if filename.endswith('_.mp4'):
            return filename[:-5]  # 移除 '_.mp4' (5個字符)
        elif filename.endswith('.mp4'):
            return filename[:-4]  # 移除 '.mp4'
        return filename
    
    def find_video_pairs(self) -> List[Tuple[str, str, str]]:
        """
        找到所有影片檔案對（扭曲影片和對應的原始影片）
        
        Returns:
            包含 (扭曲影片路徑, 原始影片路徑, 完整名稱) 的列表
        """
        video_pairs = []
        skipped_count = 0
        
        for video_file in self.mp4_dir.glob("*.mp4"):
            # 跳過原始影片檔案
            if "pristine" in video_file.name:
                continue
                
            # 提取完整名稱（包含 bitrate）
            full_name = self.extract_base_name(str(video_file))
            if not full_name:
                print(f"警告：無法解析檔案名稱 {video_file}，跳過...")
                continue
                
            # 檢查是否已經處理過
            if self.is_already_processed(full_name):
                print(f"跳過已處理的影片: {full_name}")
                skipped_count += 1
                continue
                
            # 從完整名稱中提取基本名稱（不含 bitrate）用於尋找 pristine 檔案
            # 例如：a91_1_832x360_30_500kbps -> a91_1_832x360_30
            match = re.match(r'(.+)_[^_]+$', full_name)
            if match:
                base_name_for_pristine = match.group(1)
            else:
                base_name_for_pristine = full_name
                
            # 尋找對應的原始影片
            pristine_file = self.mp4_dir / f"{base_name_for_pristine}_pristine_.mp4"
            if not pristine_file.exists():
                print(f"警告：找不到原始影片 {pristine_file}，跳過 {video_file}")
                continue
                
            video_pairs.append((str(video_file), str(pristine_file), full_name))
            
        if skipped_count > 0:
            print(f"跳過了 {skipped_count} 個已處理的影片")
            
        return video_pairs
    
    def calculate_psnr_per_frame(self, distorted_path: str, reference_path: str) -> List[float]:
        """
        使用 FFmpeg 計算逐幀 PSNR
        
        Args:
            distorted_path: 扭曲影片路徑
            reference_path: 參考影片路徑
            
        Returns:
            每幀的 PSNR 值列表
        """
        psnr_values = []
        
        try:
            # 使用當前目錄的簡單檔名來避免路徑問題
            temp_log = f"psnr_{os.path.basename(distorted_path).replace('.mp4', '')}.log"
            
            # 構建 FFmpeg 命令
            cmd = [
                'ffmpeg', '-y', '-i', distorted_path, '-i', reference_path,
                '-filter_complex', 
                '[0:v]setpts=PTS-STARTPTS[v0];[1:v]setpts=PTS-STARTPTS[v1];[v0][v1]psnr=stats_file=' + temp_log,
                '-f', 'null', '-'
            ]
            
            # 執行 FFmpeg
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            # 從統計檔案讀取逐幀 PSNR 值
            if os.path.exists(temp_log):
                with open(temp_log, 'r') as f:
                    for line in f:
                        # 從每行提取 psnr_avg 值
                        match = re.search(r'psnr_avg:([0-9]+\.[0-9]+)', line)
                        if match:
                            psnr_values.append(float(match.group(1)))
                            
            # 清理臨時檔案
            if os.path.exists(temp_log):
                os.unlink(temp_log)
                
        except Exception as e:
            print(f"計算 PSNR 時發生錯誤: {e}")
            
        return psnr_values
    
    def calculate_ssim_per_frame(self, distorted_path: str, reference_path: str) -> List[float]:
        """
        使用 FFmpeg 計算逐幀 SSIM
        
        Args:
            distorted_path: 扭曲影片路徑
            reference_path: 參考影片路徑
            
        Returns:
            每幀的 SSIM 值列表
        """
        ssim_values = []
        
        try:
            # 使用當前目錄的簡單檔名來避免路徑問題
            temp_log = f"ssim_{os.path.basename(distorted_path).replace('.mp4', '')}.log"
            
            # 構建 FFmpeg 命令
            cmd = [
                'ffmpeg', '-y', '-i', distorted_path, '-i', reference_path,
                '-filter_complex', 
                '[0:v]setpts=PTS-STARTPTS[v0];[1:v]setpts=PTS-STARTPTS[v1];[v0][v1]ssim=stats_file=' + temp_log,
                '-f', 'null', '-'
            ]
            
            # 執行 FFmpeg
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            # 從統計檔案讀取逐幀 SSIM 值
            if os.path.exists(temp_log):
                with open(temp_log, 'r') as f:
                    for line in f:
                        # 從每行提取 ssim_avg 值 (All 欄位)
                        match = re.search(r'All:([0-9]+\.[0-9]+)', line)
                        if match:
                            ssim_values.append(float(match.group(1)))
                            
            # 清理臨時檔案
            if os.path.exists(temp_log):
                os.unlink(temp_log)
                
        except Exception as e:
            print(f"計算 SSIM 時發生錯誤: {e}")
            
        return ssim_values
    
    def calculate_vmaf_per_frame(self, distorted_path: str, reference_path: str) -> List[float]:
        """
        使用 FFmpeg 計算逐幀 VMAF
        
        Args:
            distorted_path: 扭曲影片路徑
            reference_path: 參考影片路徑
            
        Returns:
            每幀的 VMAF 值列表
        """
        vmaf_values = []
        
        try:
            # 檢查 FFmpeg 是否支援 libvmaf
            check_cmd = ['ffmpeg', '-filters']
            check_result = subprocess.run(check_cmd, capture_output=True, text=True)
            
            if 'libvmaf' not in check_result.stdout:
                print("警告：FFmpeg 不支援 libvmaf，VMAF 值將設為 N/A")
                return []
                
            # 使用當前目錄的簡單檔名來避免路徑問題
            temp_log = f"vmaf_{os.path.basename(distorted_path).replace('.mp4', '')}.json"
                
            # 構建 FFmpeg 命令
            cmd = [
                'ffmpeg', '-y', '-i', distorted_path, '-i', reference_path,
                '-filter_complex', 
                f'[0:v]setpts=PTS-STARTPTS[v0];[1:v]setpts=PTS-STARTPTS[v1];[v0][v1]libvmaf=log_path={temp_log}:log_fmt=json',
                '-f', 'null', '-'
            ]
            
            # 執行 FFmpeg
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            # 從 JSON 檔案讀取逐幀 VMAF 值
            if os.path.exists(temp_log):
                try:
                    with open(temp_log, 'r') as f:
                        data = json.load(f)
                        
                    # 提取每幀的 VMAF 值
                    if 'frames' in data:
                        for frame in data['frames']:
                            if 'metrics' in frame and 'vmaf' in frame['metrics']:
                                vmaf_values.append(float(frame['metrics']['vmaf']))
                except json.JSONDecodeError:
                    print("警告：無法解析 VMAF JSON 結果")
                    
            # 清理臨時檔案
            if os.path.exists(temp_log):
                os.unlink(temp_log)
                
        except Exception as e:
            print(f"計算 VMAF 時發生錯誤: {e}")
            
        return vmaf_values
    
    def process_video_pair(self, distorted_path: str, reference_path: str, full_name: str):
        """
        處理單個影片對，計算所有品質指標並儲存結果
        
        Args:
            distorted_path: 扭曲影片路徑
            reference_path: 參考影片路徑
            full_name: 完整名稱（包含 bitrate）
        """
        print(f"正在處理影片: {full_name}")
        
        # 創建輸出目錄，使用完整名稱（包含 bitrate）
        output_dir = self.output_base_dir / full_name
        output_dir.mkdir(exist_ok=True)
        
        # 計算各種品質指標
        print("  計算 PSNR...")
        psnr_values = self.calculate_psnr_per_frame(distorted_path, reference_path)
        
        print("  計算 SSIM...")
        ssim_values = self.calculate_ssim_per_frame(distorted_path, reference_path)
        
        print("  計算 VMAF...")
        vmaf_values = self.calculate_vmaf_per_frame(distorted_path, reference_path)
        
        # 確定最大幀數
        max_frames = max(len(psnr_values), len(ssim_values), len(vmaf_values)) if any([psnr_values, ssim_values, vmaf_values]) else 0
        
        if max_frames == 0:
            print(f"  警告：無法計算 {full_name} 的任何品質指標")
            return
            
        # 創建 CSV 檔案
        csv_path = output_dir / f"{full_name}_quality_metrics.csv"
        
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['frame', 'psnr', 'ssim', 'vmaf'])
            
            for i in range(max_frames):
                psnr = psnr_values[i] if i < len(psnr_values) else 'N/A'
                ssim = ssim_values[i] if i < len(ssim_values) else 'N/A'
                vmaf = vmaf_values[i] if i < len(vmaf_values) else 'N/A'
                
                writer.writerow([i + 1, psnr, ssim, vmaf])
                
        print(f"  結果已儲存至: {csv_path}")
        print(f"  處理了 {max_frames} 幀")
    
    def run(self):
        """
        執行完整的品質評估流程
        """
        print("開始 Full Reference Video Quality Assessment")
        print(f"輸入目錄: {self.mp4_dir}")
        print(f"輸出目錄: {self.output_base_dir}")
        print(f"跳過已存在結果: {'是' if self.skip_existing else '否'}")
        
        # 找到所有影片對
        video_pairs = self.find_video_pairs()
        
        if not video_pairs:
            print("所有影片都已處理完成或未找到任何影片檔案對")
            return
            
        print(f"需要處理 {len(video_pairs)} 個影片檔案對")
        
        # 處理每個影片對
        for i, (distorted_path, reference_path, full_name) in enumerate(video_pairs, 1):
            print(f"\n[{i}/{len(video_pairs)}] 處理: {full_name}")
            print(f"  扭曲影片: {distorted_path}")
            print(f"  參考影片: {reference_path}")
            
            try:
                self.process_video_pair(distorted_path, reference_path, full_name)
            except Exception as e:
                print(f"  錯誤：處理 {full_name} 時發生錯誤: {e}")
                continue
                
        print(f"\n完成！處理了 {len(video_pairs)} 個影片")


def main():
    """
    主函數
    """
    try:
        # 創建品質評估實例 - 預設跳過已存在的結果
        quality_assessor = FullReferenceVideoQuality(
            mp4_dir="./mp4_bicubic",
            output_base_dir="./FR_frame",
            skip_existing=True  # 設定為 False 可強制重新處理所有影片
        )
        
        # 執行評估
        quality_assessor.run()
        
    except KeyboardInterrupt:
        print("\n用戶中斷執行")
    except Exception as e:
        print(f"執行時發生錯誤: {e}")


if __name__ == "__main__":
    main()