import pandas as pd

# 讀取 CSV
df = pd.read_csv("mos_files/LIVE-Meta-Gaming_metadata.csv")

# 修改 Filename 欄位，只保留檔名
df['Filename'] = df['Filename'].apply(lambda x: x.split('/')[-1])

# 儲存回 CSV（覆蓋原檔或另存新檔）
df.to_csv("mos_files/LIVE-Meta-Gaming_metadata.csv", index=False)