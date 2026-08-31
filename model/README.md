# MedEV Model — English–Vietnamese Medical Translation

Thư mục `model` chứa toàn bộ phần dữ liệu và mô hình của đồ án: raw parallel corpus, notebook EDA/cleaning, processed train/validation/test splits, source fine-tune LoRA, source đánh giá, training log, predictions, metrics và Kaggle inference notebook.

## Tổng quan

| Hạng mục               | Cấu hình                                                                                     |
| ------------------------ | ---------------------------------------------------------------------------------------------- |
| NLP task                 | Machine Translation: English → Vietnamese                                                     |
| Domain                   | Medical, health and scientific text                                                            |
| Base model               | `google/madlad400-3b-mt`                                                                     |
| Adapter                  | LoRA trên attention modules`q`, `v`                                                       |
| Precision                | BF16, TF32 enabled                                                                             |
| Epoch                    | 3                                                                                              |
| Max source/target length | 200 / 200 tokens                                                                               |
| Dataset                  | 80.000 train / 10.000 validation / 10.000 test                                                 |
| Evaluation               | SacreBLEU 2.3.1 và chrF                                                                       |
| Trained adapter          | [NguyenAn05/MedEV-MADLAD400-3B-LoRA](https://huggingface.co/NguyenAn05/MedEV-MADLAD400-3B-LoRA) |

## Cấu trúc

```text
model/
├── data/
│   ├── raw/                       # EN/VI text files trước cleaning
│   └── processed/                 # train.jsonl, valid.jsonl, test.jsonl
├── notebooks/
│   ├── eda_and_cleaning.ipynb     # EDA, cleaning, sampling và split
│   └── kaggle_inference.ipynb     # GPU inference API + ngrok
├── results/
│   ├── evaluation/
│   │   ├── baseline/
│   │   └── finetune/
│   ├── training_log.csv
│   ├── training_log.json
│   └── training_metadata.json
├── scripts/
│   └── classify_numeric_mismatches.py
├── src/
│   ├── common/                    # settings, Modal runtime, fingerprints
│   ├── finetune/                  # LoRA training và artifact export
│   └── evaluate/                  # generation, BLEU/chrF và comparison
├── .env.example
└── requirements.txt
```

## Dependency local

Khuyến nghị Python 3.11 cho phần model/Modal. Từ thư mục `model`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`requirements.txt` phục vụ notebook và Modal CLI ở máy local. PyTorch, Hugging Face Datasets, PEFT, Accelerate và các dependency chạy cloud được pin trong `src/common/runtime.py` và cài vào Modal image, vì vậy không cần GPU local để chạy các Modal job.

## Flow 1 — Chuẩn bị dữ liệu

### Raw corpus

Các file raw phải ghép cặp theo đúng thứ tự dòng:

```text
data/raw/train.en.txt ↔ data/raw/train.vi.txt   340.897 cặp
data/raw/val.en.txt   ↔ data/raw/val.vi.txt       8.939 cặp
data/raw/test.en.txt  ↔ data/raw/test.vi.txt      8.960 cặp
```

Tổng raw corpus hiện có là 358.796 cặp câu. Repository không nhúng metadata mô tả nguồn upstream hoặc giấy phép của corpus. Khi nộp bài, nhóm phải ghi tên nguồn, URL, phiên bản/ngày truy cập và license chính xác trong report hoặc tài liệu provenance riêng; không nên suy đoán từ nội dung file.

### Chạy EDA và cleaning

```powershell
cd model
.\.venv\Scripts\jupyter-lab.exe notebooks\eda_and_cleaning.ipynb
```

Chạy notebook từ trên xuống. Notebook thực hiện flow sau:

```text
Load 6 raw files
  → kiểm tra UTF-8 và alignment EN–VI
  → merge corpus và lưu source lineage
  → EDA độ dài, ký tự, duplicate và numeric mismatch
  → rule-based cleaning
  → loại extreme length ngoài P1–P99
  → stratified sample 100.000 cặp với seed 42
  → split 80.000 / 10.000 / 10.000
  → thêm target token <2vi>
  → export JSONL
  → thống kê độ dài SentencePiece token trên train set
```

### Processed schema

Mỗi dòng JSONL có đúng ba field:

```json
{"id": 1, "input": "<2vi> English source", "target": "Bản dịch tiếng Việt"}
```

| File                           | Số dòng | Mục đích                                              |
| ------------------------------ | --------: | -------------------------------------------------------- |
| `data/processed/train.jsonl` |    80.000 | Cập nhật LoRA weights                                  |
| `data/processed/valid.jsonl` |    10.000 | Validation loss và chọn best checkpoint                |
| `data/processed/test.jsonl`  |    10.000 | Đánh giá baseline/fine-tuned, không dùng để train |

## Flow 2 — Cấu hình Modal và Hugging Face

Copy file môi trường:

```powershell
Copy-Item .env.example .env
```

Các biến chính:

```dotenv
HF_TOKEN=hf_your_write_token
HF_REPO_ID=YOUR_HF_USERNAME/medev-madlad400-3b-lora
HF_PRIVATE_REPO=true
HF_UPLOAD_PREDICTIONS=false

FINETUNE_EPOCHS=3
LEARNING_RATE=0.0001
TRAIN_BATCH_SIZE=32
VALIDATION_BATCH_SIZE=64
GRADIENT_ACCUMULATION_STEPS=1
MAX_SOURCE_LENGTH=200
MAX_TARGET_LENGTH=200
LORA_RANK=16
LORA_ALPHA=32

GENERATION_BATCH_SIZE=32
GENERATION_MAX_NEW_TOKENS=200
NUM_BEAMS=4
```

Không commit `.env`. `HF_TOKEN` cần quyền đọc base model và quyền ghi vào model repository đích. Kiểm tra Modal CLI:

```powershell
.\.venv\Scripts\modal.exe profile current
.\.venv\Scripts\modal.exe environment list
```

Tên Modal environment đã dùng trong các lệnh lịch sử của project là `final-SL`. Nếu tài khoản của bạn dùng environment khác, thay giá trị sau `-e`.

## Flow 3 — Fine-tune LoRA

### Cấu hình của submitted adapter

Adapter công khai hiện tại được tạo với cấu hình ghi trong `results/training_metadata.json`:

| Tham số                    |    Giá trị thực tế |
| --------------------------- | ---------------------: |
| Train batch/device          |                     16 |
| Validation batch/device     |                     32 |
| Gradient accumulation       |                      2 |
| Effective train batch       |                     32 |
| Learning rate               |               `1e-4` |
| Epoch                       |                      3 |
| LoRA rank / alpha / dropout |         16 / 32 / 0,05 |
| LoRA target modules         |           `q`, `v` |
| Best validation loss        |             0,92951256 |
| GPU                         | NVIDIA H100 80 GB HBM3 |

Các giá trị trong `.env.example` là default cho lần chạy mới, không phải toàn bộ cấu hình lịch sử của submitted adapter. Muốn tái lập đúng submitted run, đặt batch thành `16`, validation batch thành `32` và gradient accumulation thành `2`.

### Điều kiện cache

`src/finetune/app.py` không tự tải base model hoặc tự tạo tokenized dataset. Job yêu cầu Modal Volume `medev-madlad-volume` đã có:

```text
/vol/huggingface/     # cached base model/tokenizer
/vol/tokenized/...    # train/validation Dataset đã token hóa
```

Repository hiện không chứa `src/cache/app.py`. Vì vậy lệnh tạo cache từ một Modal Volume trống không có trong source hiện tại. Không chạy một command `src.cache.app` được sao chép từ tài liệu cũ vì module đó không tồn tại.

Khi Volume cache đã tồn tại, chạy fine-tune:

```powershell
.\.venv\Scripts\modal.exe run -e final-SL -d -n medev-finetune -m src.finetune.app
```

Theo dõi:

```powershell
.\.venv\Scripts\modal.exe app logs medev-finetune -f -e final-SL
```

Job chọn checkpoint có validation loss thấp nhất, lưu adapter/tokenizer/log/metadata vào Volume và upload artifact lên Hugging Face Hub. Base model 3B không bị upload lại.

## Flow 4 — Đánh giá model

Evaluation dùng cùng test set 10.000 mẫu và cùng generation config cho baseline và fine-tuned model:

```text
SacreBLEU 2.3.1
  tokenizer: 13a
  smoothing: exponential
chrF
  character order: 6
  word order: 0
generation
  num_beams: 4
  do_sample: false
  early_stopping: true
```

Khi Modal Volume đã cache base model, chạy baseline:

```powershell
.\.venv\Scripts\modal.exe run -e final-SL -d -n medev-baseline -m src.evaluate.app::baseline
```

Sau khi adapter đã có trên Hugging Face, chạy post-fine-tuning evaluation:

```powershell
.\.venv\Scripts\modal.exe run -e final-SL -d -n medev-final-eval -m src.evaluate.app::finetuned
```

Pipeline dùng SHA-256 của test set và fingerprint của generation config để ngăn so sánh hai run không tương thích.

### Kết quả đã ghi nhận

| Run                     |    BLEU |    chrF |
| ----------------------- | ------: | ------: |
| Base MADLAD-400         | 37,7536 | 54,0361 |
| MADLAD-400 + MedEV LoRA | 46,6252 | 61,8759 |
| Delta                   | +8,8716 | +7,8398 |

Local results dùng thư mục `results/evaluation/finetune`; Hugging Face artifact dùng path `evaluations/finetuned`.

## Flow 5 — Chạy inference API trên Kaggle

Đây là flow khuyến nghị cho demo web vì không yêu cầu GPU local.

1. Tạo Kaggle Notebook mới và import `notebooks/kaggle_inference.ipynb`.
2. Bật Accelerator GPU và Internet.
3. Chạy cell cài dependency.
4. Notebook tải base model và adapter `NguyenAn05/MedEV-MADLAD400-3B-LoRA`.
5. Điền ngrok auth token vào biến `NGROK_TOKEN`.
6. Chạy cell server và giữ session hoạt động.

Notebook cung cấp:

```text
GET  /health
POST /translate
GET  /docs
```

Payload thử nghiệm:

```json
{
  "text": "The patient was diagnosed with acute myocardial infarction.",
  "max_new_tokens": 200
}
```

Response:

```json
{
  "translated_text": "...",
  "inference_time_ms": 1234.5
}
```

Copy URL đầy đủ kết thúc bằng `/translate` vào `web/backend/.env`:

```dotenv
HTK_TRANSLATION_ENDPOINT_URL=https://example.ngrok-free.app/translate
HTK_TRANSLATION_ENDPOINT_TOKEN=
```

Với Kaggle/ngrok, endpoint token phải để trống; ngrok auth token chỉ đặt trong Kaggle notebook.

## Artifact đã công bố

Hugging Face repository hiện có các artifact cần cho LoRA inference:

```text
adapter_config.json
adapter_model.safetensors
spiece.model
tokenizer.json
tokenizer_config.json
special_tokens_map.json
training_args.bin
training_log.csv
training_log.json
training_metadata.json
evaluations/baseline/metrics.json
evaluations/finetuned/metrics.json
```

## Xử lý sự cố

- `Missing CPU-tokenized dataset`: Modal Volume chưa có tokenized cache tương ứng với fingerprint và max length.
- `local_files_only` không tìm thấy model: base model/tokenizer chưa được cache trong `/vol/huggingface`.
- CUDA OOM khi evaluation: giảm `GENERATION_BATCH_SIZE` cho cả baseline và fine-tuned run rồi chạy lại cả hai.
- Không tải được Hugging Face adapter: kiểm tra `HF_TOKEN`, quyền repository và `HF_REPO_ID`.
- Kaggle báo CUDA unavailable: bật GPU accelerator và restart session.
- ngrok URL không truy cập được: Kaggle session đã dừng hoặc URL đã thay đổi.

Xem Modal app đang chạy:

```powershell
.\.venv\Scripts\modal.exe app list -e final-SL
```

Dừng app ngoài ý muốn:

```powershell
.\.venv\Scripts\modal.exe app stop APP_ID_OR_NAME -e final-SL
```
