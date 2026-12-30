# 獨立像素與遮罩保護驗證（PIXEL-INTEGRITY）

本驗證由 [`verify_pixel_integrity.py`](verify_pixel_integrity.py) 直接解碼 `docs/reliability-2027/phase5.2/run/samples/` 之原圖與產物計算，未引用 Codex 預先產生的差異統計。原始輸出見 [`raw/pixel_integrity.json`](raw/pixel_integrity.json)。

## 一、檔案完整性與格式檢查

| 項目 | 結果 | 實測值 |
|---|---|---|
| 原圖尺寸與模式 | **PASS** | `2560 × 1440`、`RGB`（`synthetic.png`） |
| 修補圖尺寸與模式 | **PASS** | `2560 × 1440`、`RGB`（`patch/patched.png`，`42,635` bytes） |
| 遮罩圖尺寸與模式 | **PASS** | `2560 × 1440`、`L` 8-bit 灰階二值（非二值像素數 = `0`） |
| 差異圖與對照圖 | **PASS** | `diff.png` `2560 × 1440` `L`；`compare.png` `588 × 192` `RGBA`（`288*2+12`） |
| 原圖 SHA-256 保持不變 | **PASS** | `8f5c0f39043e5b3cc68411556576ba8133c9dbf47b3c8fc69da5eceee135f264`（與 `patch.json` 一致） |
| 修補圖 SHA-256 一致性 | **PASS** | `e240f583f5e9010be1b86a9d81c704b9ac2f7432a328b9aebf12a62f064faa01`（與 `patch/patch.json` 一致） |

## 二、四類獨立像素統計（嚴格區分）

| 統計指標 | 實測像素數 | 說明 |
|---|---:|---|
| 授權矩形（`box = [1468, 620, 1756, 812]`）面積 | `55,296` | `288 × 192` |
| **授權矩形外變動像素（`outside_box_changed`）** | **`0`** | 允許框外共 `3,631,104` 像素完全無變動 |
| **實際修補遮罩外變動像素（`outside_mask_changed`）** | **`0`** | 遮罩外零變動、無重壓縮全圖漂移 |
| **遮罩內變動像素（`inside_mask_changed`）** | **`482`** | 僅第三聲調號區域發生預期變化 |
| **全圖總變動像素（`total_changed`）** | **`482`** | 與遮罩內變動完全相等 |
| `diff.png` 逐像素誤差（`diff_image_pixel_mismatches`） | **`0`** | 3,686,400 像素全數符合 `max(|ΔR|,|ΔG|,|ΔB|,|ΔA|)` |

## 三、授權範圍內非指定區域保護說明

- 在此合成 `replace` 樣本中，`mask.png` 為完整的 `288 × 192` 矩形（`inside_box_outside_mask_total = 0`），矩形內背景由核准的無字底圖 `plate.png` 與 `alpha_composite` 保護。
- 在 `visual_precision.py:217-220` 實作中，系統使用 `result.paste(..., region)` 與 `not ImageChops.subtract(diff, mask).getbbox()`，因此當呼叫端傳入非矩形緊緻遮罩時，**矩形內但遮罩外的像素同樣受到零變動保護**。
