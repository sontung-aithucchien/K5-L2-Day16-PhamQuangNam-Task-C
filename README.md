# Day 16 · Đề C · Chọn mẫu đa dạng trong ngân sách gán nhãn

So sánh hai cách chọn cùng số ảnh. Đo mức đa dạng và xem mỗi cách còn giữ được bao nhiêu mẫu khó. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề C. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Chốt `K` trong khoảng **15–25 ảnh** và dùng cùng kho cho cả hai cách. Đối chứng có thể chọn ngẫu nhiên hoặc chỉ chọn theo điểm tin cậy thấp.
- Điền `evidence/selected.csv`. Ghi `method=baseline` hoặc `method=proposed`, đánh `rank` từ 1 đến `K` cho mỗi cách. `verified=true` khi đã xác minh ảnh là mẫu khó, `false` khi đã kiểm và ảnh không khó. Dùng `scene_id=unknown` nếu chưa xác định được cảnh.
- Trong `evidence/pairs.csv`, cả `left_id` và `right_id` phải có trong `selected.csv` với cùng `method`. Ghi mỗi cặp một lần. Cùng cách lấy và kiểm cặp cho hai phương pháp. Nếu chỉ kiểm một phần, ghi số cặp đã kiểm của mỗi cách.
- Báo số nhóm cảnh, số cặp gần trùng trên số cặp đã kiểm và tỷ lệ mẫu khó. Hiển thị các ảnh đã chọn bằng tư liệu được phép chia sẻ. Dùng nhãn hoặc nhận xét độc lập để kiểm chứng độ đa dạng.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Mẫu trong danh sách đã chọn phải thuộc `pool`. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "C",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "image",
    "baseline": {
      "name": "Chọn ngẫu nhiên",
      "seed": 16
    },
    "proposed": {
      "name": "Chọn từ nhiều cụm ảnh",
      "seed": 16
    },
    "split_rule": "Cả hai cách chọn từ cùng kho ứng viên.",
    "verification_rule": "Dùng nhãn xem lại bằng mắt để xác nhận cảnh và các mẫu khó.",
    "k": 15,
    "pair_review_rule": "Lấy cùng số cặp theo một quy tắc cho mỗi cách rồi kiểm bằng mắt.",
    "hard_sample_rule": "Mẫu khó có đối tượng mục tiêu bị che khuất một phần."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
img-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

Bảng `selected.csv` trích hai dòng đầu của mỗi cách. Với `K=15`, tiếp tục điền hạng 3 đến 15 cho mỗi cách, rồi thêm các cặp thực sự đã kiểm.

`evidence/selected.csv`

```csv
method,rank,sample_id,verified,reference,scene_id
baseline,1,img-01,true,README.md,scene-01
baseline,2,img-02,false,README.md,scene-01
proposed,1,img-16,true,README.md,scene-08
proposed,2,img-17,false,README.md,scene-09
```

`evidence/pairs.csv`

```csv
method,left_id,right_id,near_duplicate,reference
baseline,img-01,img-02,true,README.md
proposed,img-16,img-17,false,README.md
```

Trong các dòng minh họa, cặp đối chứng gần trùng còn cặp đề xuất không gần trùng. Tính tỷ lệ mẫu khó và số nhóm cảnh sau khi điền đủ danh sách của hai cách.

## Khung báo cáo nộp bài

Điền nội dung thật dưới từng mục sau.

### Vấn đề và nghiên cứu

- **Phạm vi & vấn đề:** Trong thực tế thu thập dữ liệu thị giác, kho ảnh thô thường bị mất cân bằng và chứa nhiều ảnh giống/gần trùng nhau trong cùng bối cảnh, trong khi ngân sách gán nhãn rất hạn chế (`K = 15` ảnh trên kho `100` ảnh). Nếu chỉ chọn các ảnh có độ tin cậy thấp nhất (`uncertainty-only`), ngân sách dễ bị lãng phí vào nhiều khung hình tương đồng của cùng một cảnh khó.
- **Giả thuyết:** Kết hợp sàng lọc độ không chắc chắn (`YOLOv8n`) với thuật toán **Core-Set (`k-Center-Greedy`)** trên không gian đặc trưng tự giám sát **DINOv2** sẽ giúp tăng số nhóm cảnh độc lập và giảm mạnh tỷ lệ cặp gần trùng, trong khi vẫn giữ được tỷ lệ mẫu khó tương đương đối chứng `uncertainty-only`.
- **Tài liệu kỹ thuật đã đọc:**
  1. **Sener & Savarese (ICLR 2018)**, *Active Learning for Convolutional Neural Networks: A Core-Set Approach* ([arXiv:1708.00489](https://arxiv.org/abs/1708.00489)) — chứng minh chọn mẫu theo lô chỉ dựa vào uncertainty tạo ra dư thừa/trùng lặp cao, và đề xuất quy bài toán về bài toán hình học $k$-Center giải bằng `k-Center-Greedy` trên không gian đặc trưng.
  2. **Oquab et al. (Meta AI, 2023)**, *DINOv2: Learning Robust Visual Features without Supervision* ([arXiv:2304.07193](https://arxiv.org/abs/2304.07193)) — cung cấp bộ trích đặc trưng Vision Transformer tự giám sát (`dinov2_vits14`, 384 chiều) biểu diễn cấu trúc cảnh và độ tương đồng ảnh rất tốt mà không cần fine-tune.
- **Lý do chọn phương pháp:** `DINOv2 + k-Center-Greedy` tất định (`seed=null`), chạy nhanh trên CPU, không cần huấn luyện lại mô hình. Việc lọc trước top 50% ảnh có độ không chắc chắn cao (từ `YOLOv8n`) trước khi chạy `k-Center-Greedy` giúp giải quyết trực tiếp cả hai vế của đề bài: **đa dạng cảnh** và **giữ lại các trường hợp khó**.

### Dữ liệu và quyền sử dụng

- **Nguồn dữ liệu:** 100 ảnh được trích lọc có kiểm soát (`seed = 16`) từ tập **COCO 2017 Validation** (5.000 ảnh gốc tại https://cocodataset.org/#download; hỗ trợ tích hợp metadata/license tương đương FiftyOne COCO integration).
- **Cách tạo tập `pool` (100 ảnh):** Để mô phỏng kho ảnh thực tế mất cân bằng có nhiều cảnh lặp lại, nhóm chọn 100 ảnh theo 7 nhóm bối cảnh lớn với số lượng không đều: `street-traffic` (30), `ski-snow` (22), `surf-ocean` (18), `tennis-court` (12), `baseball-field` (8), `train-railway` (5), `kitchen-dining` (5). Toàn bộ 100 mẫu đều có `role=pool` trong `data_manifest.csv`. Không tách `train/test` vì PoC không huấn luyện lại mô hình; nhãn ground-truth COCO chỉ dùng sau cùng để kiểm chứng độc lập, tuyệt đối không đưa vào thuật toán chọn mẫu.
- **Quyền sử dụng (đã kiểm ngày 2026-11-30 bởi nhóm `PhamQuangNam`):**
  - **Nhãn COCO 2017:** Giấy phép `CC BY 4.0` (COCO Consortium).
  - **Ảnh gốc COCO (từ Flickr):** Mỗi ảnh có giấy phép riêng; nhóm **chỉ lọc các ảnh có giấy phép mở cho phép chia sẻ kèm ghi nguồn** gồm `Attribution License (CC BY 2.0)` và `Attribution-ShareAlike License (CC BY-SA 2.0)` (`rights_status=allowed`, `share_allowed=yes`, `approved_use=lab`), lưu đầy đủ `source_item_id`, `source_url`, `license_ref` và `checksum` SHA-256 trong `data_manifest.csv`.
  - **Mô hình sử dụng:** `DINOv2` (`Apache-2.0`, tải qua `timm`) và `YOLOv8n` (`AGPL-3.0`, Ultralytics, dùng cho mục đích học thuật/PoC).
- **Giới hạn dữ liệu:** Nhãn 7 nhóm thô ban đầu dựa trên sự xuất hiện của đối tượng COCO nên một số ảnh (như `street-traffic`) có thể chứa nhiều bối cảnh thị giác khác nhau; vì vậy nhóm kiểm chứng độc lập bằng mắt để gán `scene_id` thị giác chi tiết trong `evidence/selected.csv`.

### Cài đặt và chạy lại

- **Môi trường đã kiểm chứng:** Python `3.12.10` (chạy hoàn toàn trên CPU), các phiên bản thư viện chính: `torch==2.15.0+cpu`, `torchvision==0.29.2+cpu`, `timm`, `ultralytics`, `scikit-learn==1.9.1`, `pandas==3.1.1`, `numpy==2.5.3`, `matplotlib==3.11.2`, `pillow==12.3.0`. Xem đầy đủ trong `requirements.txt`.
- **Các bước chạy lại khi demo:**

```bash
# 1. Cài đặt thư viện
pip install -r requirements.txt

# 2. Tải metadata COCO 2017 val & 100 ảnh giấy phép mở, sinh data_manifest.csv
python src/prepare_coco_pool.py

# 3. Chạy PoC (DINOv2 + YOLOv8n + Baseline vs Proposed) và xuất hình minh họa
python src/run_poc.py

# 4. Kiểm tra tự động toàn bộ schema submission.json, data_manifest.csv và evidence/*.csv
python src/validate_submission.py
```

### Đối chứng và kết quả

- **Điều kiện so sánh:** Cùng kho `pool = 100` ảnh (`data_manifest.csv`), cùng ngân sách `K = 15` ảnh, đơn vị đánh giá là `image`, cả hai thuật toán đều tất định (`seed = null`).
  - **Baseline (`Uncertainty-only Top-15`):** Chọn 15 ảnh có điểm không chắc chắn `YOLOv8n` cao nhất (`0.5 * (1 - mean_conf) + 0.5 * ratio(conf < 0.55)`).
  - **Proposed (`Uncertainty-guided DINOv2 k-Center-Greedy`):** Lọc top 50% ảnh có độ không chắc chắn cao nhất (`50/100`), khởi tạo bằng ảnh có uncertainty cao nhất rồi chạy `k-Center-Greedy` trên khoảng cách cosine của embedding `DINOv2 (ViT-S/14)` để chọn đủ 15 ảnh.
- **Quy tắc kiểm chứng độc lập:**
  - *Đa dạng cảnh (`scene_id`):* Kiểm tra bằng mắt trên `outputs/baseline_grid.png` và `outputs/proposed_grid.png` để gán bối cảnh thị giác thực tế.
  - *Cặp gần trùng (`near_duplicate`):* Lấy cùng quy tắc **Top-15 cặp có độ tương đồng cosine cao nhất** trong 15 ảnh của mỗi phương pháp (tổng 30 cặp), rồi kiểm tra bằng mắt trên `outputs/pairs_review_baseline.png` và `outputs/pairs_review_proposed.png`.
  - *Mẫu khó (`verified`):* Đối chiếu nhãn ground-truth COCO (ảnh có `>= 6` đối tượng, hoặc `>= 2` đối tượng nhỏ `< 32x32 px`, hoặc `iscrowd=1`) và xác nhận bằng mắt.

| Chỉ số đánh giá (đơn vị: ảnh / cặp) | Baseline (`Uncertainty-only`) | Proposed (`Uncertainty + DINOv2 Core-Set`) | Ghi chú & Đường dẫn bằng chứng |
| --- | --- | --- | --- |
| **Số nhóm cảnh thị giác độc lập** | **11 / 15** | **15 / 15** (+4 cảnh) | `evidence/selected.csv` (`baseline` lặp 3 ảnh `tennis-match`, 2 `night-intersection`, 2 `ocean-surfing`) |
| **Số cặp gần trùng / số cặp đã kiểm** | **3 / 15 (20.0%)** | **0 / 15 (0.0%)** | `evidence/pairs.csv`, `outputs/pairs_review_baseline.png`, `outputs/pairs_review_proposed.png` |
| **Tỷ lệ mẫu khó đã xác minh** | **13 / 15 (86.7%)** | **13 / 15 (86.7%)** | `evidence/selected.csv` (`verified=true`), giữ nguyên 100% tỷ lệ mẫu khó |
| **Độ tương đồng cosine lớn nhất (`max_cos`)** | `0.544` | **`0.148`** (giảm 3.7×) | `outputs/poc_results.json` (chỉ số tham khảo bổ sung) |
| **Độ tương đồng cosine trung bình (`mean_cos`)** | `0.055` | **`0.025`** (giảm 2.2×) | `outputs/coverage_pca.png` |

- **Hình minh họa trực quan:**
  - Tập 15 ảnh `baseline`: `outputs/baseline_grid.png`
  - Tập 15 ảnh `proposed`: `outputs/proposed_grid.png`
  - Biểu đồ độ phủ 2D (PCA trên embedding DINOv2): `outputs/coverage_pca.png`
  - Bảng đối chiếu 15 cặp tương đồng nhất của mỗi cách: `outputs/pairs_review_baseline.png` và `outputs/pairs_review_proposed.png`

![Baseline Grid](outputs/baseline_grid.png)

![Proposed Grid](outputs/proposed_grid.png)

![Coverage PCA](outputs/coverage_pca.png)

### Phân tích lỗi và bước tiếp theo

- **Ca sai / hạn chế #1 — Nhạy cảm với điểm ngoại lai (Outlier Sensitivity):**
  - Trong tập `proposed` (`outputs/proposed_grid.png`), ảnh `#8 coco-008` (chụp cận đôi chân trên ván trượt, không phải mẫu khó — `verified=false`, chỉ 5 đối tượng lớn) và ảnh `#4 coco-048` (phòng trưng bày bồn rửa gốm cổ, khác hẳn cảnh bếp thông thường) được `k-Center-Greedy` chọn vì chúng nằm rất xa tâm cụm trong không gian embedding DINOv2.
  - Hiện tượng này khớp đúng với hạn chế mà chính **Sener & Savarese (2018)** chỉ ra về thuật toán $k$-Center thuần: khoảng cách cực đại (min-max) dễ bị kéo về phía các điểm ngoại lai (outliers) ít giá trị huấn luyện.
- **Ca sai / hạn chế #2 — Lệch giữa uncertainty của detector và độ khó thực tế:**
  - Ảnh `#10 coco-069` (lướt sóng rõ nét, chỉ có 2 đối tượng lớn, `verified=false`) vẫn bị cả `baseline` và `proposed` chấm `uncertainty = 0.80` vì `YOLOv8n` phát hiện bọt sóng/ván lướt với độ tin cậy thấp. Điều này cho thấy chỉ dùng điểm tin cậy của một detector đơn lẻ có thể tạo ra dương tính giả về "mẫu khó".
- **Hướng xử lý & kiểm chứng tiếp theo:**
  1. Áp dụng biến thể **Robust k-Center** hoặc lọc mật độ lân cận ($k$-NN density filtering) để loại bỏ các điểm ngoại lai cô lập trước khi chọn mẫu.
  2. Thử nghiệm quy mô lớn hơn (`pool = 1.000` ảnh, `K = 50`) và đo trực tiếp độ cải thiện mAP khi fine-tune thực sự một mô hình trên tập `baseline` vs `proposed`.

### Demo và đóng góp

- **Thông tin nhóm:** Nhóm `PhamQuangNam`.

| MSSV | Họ và tên | Vai trò | Đóng góp chính |
| --- | --- | --- | --- |
| `2A202603111` | **Phạm Quang Nam** | Nhóm trưởng | Định hướng bài toán, tổng hợp tài liệu nghiên cứu (Core-Set & DINOv2), điều phối tiến độ và trình bày demo |
| `2A202603071` | **Đào Vũ Ngọc Anh** | Thành viên | Xây dựng pipeline PoC (`prepare_coco_pool.py`, `run_poc.py`, `validate_submission.py`), trích đặc trưng DINOv2 + YOLOv8n, trực quan hóa kết quả và hoàn thiện báo cáo |
| `2A202603151` | **Trần Đức Hải** | Thành viên | Thu thập tài liệu và kho ảnh, lọc kho 100 ảnh COCO 2017 mở, kiểm tra giấy phép và hoàn thiện `data_manifest.csv` |
| `2A202603053` | **Nguyễn Sơn Tùng** | Thành viên | Kiểm chứng độc lập bằng mắt trên 30 ảnh (`evidence/selected.csv`) và 30 cặp ảnh (`evidence/pairs.csv`), rà soát ca sai và kiểm thử chạy lại |

- **Bước chạy demo nhanh (1 lệnh kiểm tra):** Chạy `python src/run_poc.py` (hoặc `python src/validate_submission.py` để xác nhận tức thì toàn bộ schema và chỉ số) rồi mở `outputs/baseline_grid.png`, `outputs/proposed_grid.png` và `outputs/pairs_review_baseline.png` để giải thích ca trùng lặp ở `baseline` (`coco-006`/`coco-031`, `coco-057`/`coco-063`, `coco-012`/`coco-031`) và ca ngoại lai ở `proposed` (`coco-008`).
